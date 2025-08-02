from django.contrib import admin
from .models import PomodoroSession, PomodoroPattern, ProductivityStats

@admin.register(PomodoroSession)
class PomodoroSessionAdmin(admin.ModelAdmin):
    list_display = ['user', 'session_type', 'duration_minutes', 'status', 'started_at']
    list_filter = ['session_type', 'status', 'started_at']
    search_fields = ['user__username']

@admin.register(PomodoroPattern)
class PomodoroPatternAdmin(admin.ModelAdmin):
    list_display = ['user', 'name', 'work_duration', 'is_default']
    list_filter = ['is_default']

@admin.register(ProductivityStats)
class ProductivityStatsAdmin(admin.ModelAdmin):
    list_display = ['user', 'date', 'pomodoros_completed', 'goal_achieved']
    list_filter = ['date', 'goal_achieved']
