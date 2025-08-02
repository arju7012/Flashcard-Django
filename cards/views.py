from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.utils import timezone
from .models import Deck, Card, StudySession, CardStudyRecord
from .forms import DeckForm, CardForm, StudyForm
from .algorithms import SpacedRepetitionAlgorithm
import json

@login_required
def deck_list(request):
    decks = Deck.objects.filter(user=request.user, is_active=True)
    return render(request, 'cards/deck_list.html', {'decks': decks})

@login_required
def deck_create(request):
    if request.method == 'POST':
        form = DeckForm(request.POST)
        if form.is_valid():
            deck = form.save(commit=False)
            deck.user = request.user
            deck.save()
            messages.success(request, 'Deck created successfully!')
            return redirect('cards:deck_detail', pk=deck.pk)
    else:
        form = DeckForm()
    return render(request, 'cards/deck_form.html', {'form': form, 'title': 'Create Deck'})

@login_required
def deck_detail(request, pk):
    deck = get_object_or_404(Deck, pk=pk, user=request.user)
    cards = deck.cards.filter(is_active=True)
    due_cards = deck.get_cards_due_for_review()
    new_cards = deck.get_new_cards()
    
    context = {
        'deck': deck,
        'cards': cards,
        'due_cards_count': due_cards.count(),
        'new_cards_count': new_cards.count(),
        'total_cards': cards.count(),
    }
    return render(request, 'cards/deck_detail.html', context)

@login_required
def card_create(request, deck_pk):
    deck = get_object_or_404(Deck, pk=deck_pk, user=request.user)
    
    if request.method == 'POST':
        form = CardForm(request.POST)
        if form.is_valid():
            card = form.save(commit=False)
            card.deck = deck
            card.save()
            messages.success(request, 'Card created successfully!')
            return redirect('cards:deck_detail', pk=deck.pk)
    else:
        form = CardForm()
    
    return render(request, 'cards/card_form.html', {
        'form': form, 
        'deck': deck, 
        'title': 'Add Card'
    })

@login_required
def study_session(request, deck_pk):
    deck = get_object_or_404(Deck, pk=deck_pk, user=request.user)
    
    # Get or create study session
    study_session = StudySession.objects.filter(
        user=request.user,
        deck=deck,
        ended_at__isnull=True
    ).first()
    
    if not study_session:
        study_cards = deck.get_study_cards(request.user.cards_per_session)
        if not study_cards:
            messages.info(request, 'No cards available for study.')
            return redirect('cards:deck_detail', pk=deck.pk)
        
        study_session = StudySession.objects.create(
            user=request.user,
            deck=deck,
            total_cards=len(study_cards)
        )
        
        # Store cards in session
        request.session['study_cards'] = [card.pk for card in study_cards]
        request.session['current_card_index'] = 0
    
    # Get current card
    study_cards_pks = request.session.get('study_cards', [])
    current_index = request.session.get('current_card_index', 0)
    
    if current_index >= len(study_cards_pks):
        # Study session completed
        study_session.ended_at = timezone.now()
        study_session.save()
        del request.session['study_cards']
        del request.session['current_card_index']
        messages.success(request, 'Study session completed!')
        return redirect('cards:deck_detail', pk=deck.pk)
    
    current_card = get_object_or_404(Card, pk=study_cards_pks[current_index])
    
    if request.method == 'POST':
        form = StudyForm(request.POST)
        if form.is_valid():
            quality = int(form.cleaned_data['quality'])
            
            # Update card with spaced repetition
            current_card.update_spaced_repetition(quality)
            
            # Record study
            CardStudyRecord.objects.create(
                study_session=study_session,
                card=current_card,
                quality_rating=quality
            )
            
            # Move to next card
            request.session['current_card_index'] = current_index + 1
            return redirect('cards:study_session', deck_pk=deck.pk)
    else:
        form = StudyForm()
    
    context = {
        'deck': deck,
        'card': current_card,
        'form': form,
        'progress': {
            'current': current_index + 1,
            'total': len(study_cards_pks)
        },
        'study_session': study_session,
    }
    
    return render(request, 'cards/study_session.html', context)

@login_required
@require_POST
def start_pomodoro_study(request, deck_pk):
    """Start a Pomodoro session with flashcard study"""
    deck = get_object_or_404(Deck, pk=deck_pk, user=request.user)
    
    # This will be called from the timer app
    data = json.loads(request.body)
    pomodoro_session_id = data.get('pomodoro_session_id')
    
    if pomodoro_session_id:
        # Link study session with Pomodoro session
        from timer.models import PomodoroSession
        pomodoro_session = get_object_or_404(PomodoroSession, pk=pomodoro_session_id)
        
        study_session = StudySession.objects.create(
            user=request.user,
            deck=deck,
            pomodoro_session=pomodoro_session
        )
        
        return JsonResponse({
            'success': True,
            'study_session_id': study_session.pk,
            'redirect_url': f'/cards/study/{deck.pk}/'
        })
    
    return JsonResponse({'success': False})
