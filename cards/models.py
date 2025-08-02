from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
import math

User = get_user_model()

class Deck(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['-updated_at']
    
    def __str__(self):
        return self.name
    
    def get_cards_due_for_review(self):
        """Get cards that are due for review based on spaced repetition"""
        now = timezone.now()
        return self.cards.filter(
            is_active=True,
            next_review_date__lte=now
        ).order_by('next_review_date')
    
    def get_new_cards(self, limit=5):
        """Get new cards that haven't been studied yet"""
        return self.cards.filter(
            is_active=True,
            times_reviewed=0
        ).order_by('created_at')[:limit]
    
    def get_study_cards(self, limit=10):
        """Get cards for study session (mix of due and new cards)"""
        due_cards = list(self.get_cards_due_for_review()[:limit//2])
        new_cards = list(self.get_new_cards(limit - len(due_cards)))
        return due_cards + new_cards

class Card(models.Model):
    DIFFICULTY_CHOICES = [
        (1, 'Again'),
        (2, 'Hard'),
        (3, 'Good'),
        (4, 'Easy'),
    ]
    
    deck = models.ForeignKey(Deck, on_delete=models.CASCADE, related_name='cards')
    front = models.TextField()
    back = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Spaced repetition fields
    ease_factor = models.FloatField(default=2.5)
    interval = models.IntegerField(default=1)  # days
    times_reviewed = models.IntegerField(default=0)
    last_reviewed = models.DateTimeField(null=True, blank=True)
    next_review_date = models.DateTimeField(default=timezone.now)
    
    is_active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['next_review_date']
    
    def __str__(self):
        return f"{self.front[:50]}..."
    
    def update_spaced_repetition(self, quality):
        """Update card based on spaced repetition algorithm (SM-2)"""
        self.times_reviewed += 1
        self.last_reviewed = timezone.now()
        
        if quality >= 3:  # Good or Easy
            if self.times_reviewed == 1:
                self.interval = 1
            elif self.times_reviewed == 2:
                self.interval = 6
            else:
                self.interval = math.ceil(self.interval * self.ease_factor)
        else:  # Again or Hard
            self.interval = 1
        
        # Update ease factor
        self.ease_factor = max(1.3, self.ease_factor + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02)))
        
        # Set next review date
        self.next_review_date = timezone.now() + timedelta(days=self.interval)
        self.save()

class StudySession(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    deck = models.ForeignKey(Deck, on_delete=models.CASCADE)
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    cards_studied = models.ManyToManyField(Card, through='CardStudyRecord')
    total_cards = models.IntegerField(default=0)
    
    # Link to timer session
    pomodoro_session = models.ForeignKey(
        'timer.PomodoroSession', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True
    )
    
    def __str__(self):
        return f"Study session for {self.deck.name} at {self.started_at}"

class CardStudyRecord(models.Model):
    study_session = models.ForeignKey(StudySession, on_delete=models.CASCADE)
    card = models.ForeignKey(Card, on_delete=models.CASCADE)
    quality_rating = models.IntegerField(choices=Card.DIFFICULTY_CHOICES)
    studied_at = models.DateTimeField(auto_now_add=True)
    time_spent = models.IntegerField(default=0)  # seconds
