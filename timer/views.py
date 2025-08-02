from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.contrib import messages
from datetime import date, timedelta
from .models import PomodoroSession, PomodoroPattern, ProductivityStats
from cards.models import Deck
import json

@login_required
def timer_dashboard(request):
    """Main timer dashboard"""
    # Get user's patterns
    patterns = PomodoroPattern.objects.filter(user=request.user)
    default_pattern = patterns.filter(is_default=True).first()
    
    if not default_pattern:
        default_pattern = PomodoroPattern.objects.create(
            user=request.user,
            name="Default",
            is_default=True
        )
    
    # Get current active session
    active_session = PomodoroSession.objects.filter(
        user=request.user,
        status__in=['active', 'paused']
    ).first()
    
    # Get user's decks for quick study access
    decks = Deck.objects.filter(user=request.user, is_active=True)[:5]
    
    # Get today's stats
    today_stats, created = ProductivityStats.objects.get_or_create(
        user=request.user,
        date=date.today(),
        defaults={'daily_pomodoro_goal': 8}
    )
    today_stats.update_stats()
    
    context = {
        'patterns': patterns,
        'default_pattern': default_pattern,
        'active_session': active_session,
        'decks': decks,
        'today_stats': today_stats,
    }
    
    return render(request, 'timer/dashboard.html', context)

@login_required
@require_POST
def start_session(request):
    """Start a new Pomodoro session"""
    data = json.loads(request.body)
    session_type = data.get('session_type', 'work')
    duration = int(data.get('duration', 25))
    deck_id = data.get('deck_id')
    
    # Check if there's already an active session
    active_session = PomodoroSession.objects.filter(
        user=request.user,
        status__in=['active', 'paused']
    ).first()
    
    if active_session:
        return JsonResponse({
            'success': False,
            'error': 'Another session is already active'
        })
    
    # Create new session
    session_data = {
        'user': request.user,
        'session_type': session_type,
        'duration_minutes': duration,
        'status': 'active'
    }
    
    if deck_id:
        try:
            deck = Deck.objects.get(pk=deck_id, user=request.user)
            session_data['study_deck'] = deck
        except Deck.DoesNotExist:
            pass
    
    session = PomodoroSession.objects.create(**session_data)
    
    return JsonResponse({
        'success': True,
        'session_id': session.pk,
        'remaining_time': session.get_remaining_time()
    })

@login_required
@require_POST
def control_session(request, session_id):
    """Control session (pause, resume, complete, cancel)"""
    session = get_object_or_404(PomodoroSession, pk=session_id, user=request.user)
    data = json.loads(request.body)
    action = data.get('action')
    
    if action == 'pause':
        session.pause_session()
    elif action == 'resume':
        session.resume_session()
    elif action == 'complete':
        session.complete_session()
        # Update cards studied if it was a work session
        if session.session_type == 'work' and session.study_deck:
            cards_studied = data.get('cards_studied', 0)
            session.cards_studied = cards_studied
            session.save()
    elif action == 'cancel':
        session.status = 'cancelled'
        session.ended_at = timezone.now()
        session.save()
    
    return JsonResponse({
        'success': True,
        'status': session.status,
        'remaining_time': session.get_remaining_time()
    })

@login_required
def session_status(request, session_id):
    """Get current session status"""
    session = get_object_or_404(PomodoroSession, pk=session_id, user=request.user)
    
    return JsonResponse({
        'status': session.status,
        'remaining_time': session.get_remaining_time(),
        'session_type': session.session_type,
        'study_deck': session.study_deck.name if session.study_deck else None
    })

@login_required
def productivity_stats(request):
    """Show productivity statistics"""
    # Get stats for the last 30 days
    end_date = date.today()
    start_date = end_date - timedelta(days=30)
    
    stats = ProductivityStats.objects.filter(
        user=request.user,
        date__range=[start_date, end_date]
    ).order_by('date')
    
    # Get recent sessions
    recent_sessions = PomodoroSession.objects.filter(
        user=request.user,
        status='completed'
    ).order_by('-started_at')[:10]
    
    # Calculate totals
    total_pomodoros = sum(stat.pomodoros_completed for stat in stats)
    total_study_time = sum(stat.total_work_time for stat in stats)
    
    context = {
        'stats': stats,
        'recent_sessions': recent_sessions,
        'total_pomodoros': total_pomodoros,
        'total_study_time': total_study_time,
        'start_date': start_date,
        'end_date': end_date,
    }
    
    return render(request, 'timer/stats.html', context)

@login_required
def pattern_settings(request):
    """Manage Pomodoro patterns"""
    patterns = PomodoroPattern.objects.filter(user=request.user)
    
    if request.method == 'POST':
        # Create or update pattern
        pattern_data = {
            'name': request.POST.get('name'),
            'work_duration': int(request.POST.get('work_duration', 25)),
            'short_break_duration': int(request.POST.get('short_break_duration', 5)),
            'long_break_duration': int(request.POST.get('long_break_duration', 15)),
            'sessions_until_long_break': int(request.POST.get('sessions_until_long_break', 4)),
        }
        
        pattern_id = request.POST.get('pattern_id')
        if pattern_id:
            # Update existing pattern
            pattern = get_object_or_404(PomodoroPattern, pk=pattern_id, user=request.user)
            for key, value in pattern_data.items():
                setattr(pattern, key, value)
            pattern.save()
            messages.success(request, 'Pattern updated successfully!')
        else:
            # Create new pattern
            pattern_data['user'] = request.user
            PomodoroPattern.objects.create(**pattern_data)
            messages.success(request, 'Pattern created successfully!')
        
        return redirect('timer:pattern_settings')
    
    return render(request, 'timer/pattern_settings.html', {'patterns': patterns})
