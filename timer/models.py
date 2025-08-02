from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta

User = get_user_model()

class PomodoroSession(models.Model):
    SESSION_TYPES = [
        ('work', 'Work'),
        ('short_break', 'Short Break'),
        ('long_break', 'Long Break'),
    ]
    
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('paused', 'Paused'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    session_type = models.CharField(max_length=20, choices=SESSION_TYPES, default='work')
    duration_minutes = models.IntegerField()  # Planned duration
    actual_duration = models.IntegerField(default=0)  # Actual time spent in seconds
    
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    paused_at = models.DateTimeField(null=True, blank=True)
    pause_duration = models.IntegerField(default=0)  # Total pause time in seconds
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    
    # Study-related fields
    study_deck = models.ForeignKey(
        'cards.Deck', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True
    )
    cards_studied = models.IntegerField(default=0)
    
    # Notes for the session
    notes = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-started_at']
    
    def __str__(self):
        return f"{self.get_session_type_display()} - {self.started_at.strftime('%Y-%m-%d %H:%M')}"
    
    def complete_session(self):
        """Mark session as completed and calculate actual duration"""
        self.status = 'completed'
        self.ended_at = timezone.now()
        
        if self.started_at:
            total_time = (self.ended_at - self.started_at).total_seconds()
            self.actual_duration = int(total_time - self.pause_duration)
        
        self.save()
        
        # Update user stats
        profile = self.user.userprofile
        if self.session_type == 'work':
            profile.total_pomodoros_completed += 1
            profile.total_study_time += self.actual_duration // 60
        profile.save()
    
    def pause_session(self):
        """Pause the current session"""
        if self.status == 'active':
            self.status = 'paused'
            self.paused_at = timezone.now()
            self.save()
    
    def resume_session(self):
        """Resume a paused session"""
        if self.status == 'paused' and self.paused_at:
            pause_time = (timezone.now() - self.paused_at).total_seconds()
            self.pause_duration += int(pause_time)
            self.status = 'active'
            self.paused_at = None
            self.save()
    
    def get_remaining_time(self):
        """Get remaining time in seconds"""
        if self.status == 'completed':
            return 0
        
        elapsed_time = 0
        if self.started_at:
            if self.status == 'paused' and self.paused_at:
                elapsed_time = (self.paused_at - self.started_at).total_seconds()
            else:
                elapsed_time = (timezone.now() - self.started_at).total_seconds()
        
        elapsed_time -= self.pause_duration
        remaining = (self.duration_minutes * 60) - elapsed_time
        return max(0, int(remaining))

class PomodoroPattern(models.Model):
    """Manage Pomodoro work/break patterns"""
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    work_duration = models.IntegerField(default=25)  # minutes
    short_break_duration = models.IntegerField(default=5)  # minutes
    long_break_duration = models.IntegerField(default=15)  # minutes
    sessions_until_long_break = models.IntegerField(default=4)
    is_default = models.BooleanField(default=False)
    
    def __str__(self):
        return f"{self.name} ({self.work_duration}m work)"

class ProductivityStats(models.Model):
    """Daily productivity statistics"""
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    date = models.DateField()
    
    pomodoros_completed = models.IntegerField(default=0)
    total_work_time = models.IntegerField(default=0)  # minutes
    total_break_time = models.IntegerField(default=0)  # minutes
    cards_studied = models.IntegerField(default=0)
    
    # Goals and achievements
    daily_pomodoro_goal = models.IntegerField(default=8)
    goal_achieved = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['user', 'date']
        ordering = ['-date']
    
    def __str__(self):
        return f"{self.user.username} - {self.date}"
    
    def update_stats(self):
        """Update daily stats based on completed sessions"""
        sessions = PomodoroSession.objects.filter(
            user=self.user,
            started_at__date=self.date,
            status='completed'
        )
        
        work_sessions = sessions.filter(session_type='work')
        break_sessions = sessions.exclude(session_type='work')
        
        self.pomodoros_completed = work_sessions.count()
        self.total_work_time = sum(s.actual_duration for s in work_sessions) // 60
        self.total_break_time = sum(s.actual_duration for s in break_sessions) // 60
        self.cards_studied = sum(s.cards_studied for s in work_sessions)
        
        self.goal_achieved = self.pomodoros_completed >= self.daily_pomodoro_goal
        self.save()
