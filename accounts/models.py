from django.contrib.auth.models import AbstractUser
from django.db import models

class CustomUser(AbstractUser):
    bio = models.TextField(max_length=500, blank=True)
    location = models.CharField(max_length=30, blank=True)
    birth_date = models.DateField(null=True, blank=True)
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)
    
    # Study preferences
    default_pomodoro_duration = models.IntegerField(default=25)  # minutes
    default_break_duration = models.IntegerField(default=5)     # minutes
    default_long_break_duration = models.IntegerField(default=15)  # minutes
    cards_per_session = models.IntegerField(default=10)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

class UserProfile(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE)
    total_study_time = models.IntegerField(default=0)  # in minutes
    total_pomodoros_completed = models.IntegerField(default=0)
    total_cards_studied = models.IntegerField(default=0)
    streak_days = models.IntegerField(default=0)
    last_study_date = models.DateField(null=True, blank=True)
    
    def __str__(self):
        return f"{self.user.username}'s Profile"
