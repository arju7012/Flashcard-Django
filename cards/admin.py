from django.contrib import admin
from .models import Deck, Card, StudySession, CardStudyRecord

@admin.register(Deck)
class DeckAdmin(admin.ModelAdmin):
    list_display = ['name', 'user', 'created_at', 'is_active']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'user__username']

@admin.register(Card)
class CardAdmin(admin.ModelAdmin):
    list_display = ['front', 'deck', 'times_reviewed', 'next_review_date', 'is_active']
    list_filter = ['deck', 'is_active', 'times_reviewed']
    search_fields = ['front', 'back']

@admin.register(StudySession)
class StudySessionAdmin(admin.ModelAdmin):
    list_display = ['user', 'deck', 'started_at', 'ended_at', 'total_cards']
    list_filter = ['started_at', 'deck']

admin.site.register(CardStudyRecord)
