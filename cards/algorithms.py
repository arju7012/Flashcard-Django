import math
from datetime import timedelta
from django.utils import timezone

class SpacedRepetitionAlgorithm:
    """
    Implementation of the SM-2 spaced repetition algorithm
    """
    
    @staticmethod
    def calculate_next_interval(card, quality):
        """
        Calculate the next review interval based on the quality of recall
        Quality: 1=Again, 2=Hard, 3=Good, 4=Easy
        """
        if quality < 3:  # Again or Hard
            return 1  # Review tomorrow
        
        if card.times_reviewed == 0:
            return 1
        elif card.times_reviewed == 1:
            return 6
        else:
            return math.ceil(card.interval * card.ease_factor)
    
    @staticmethod
    def calculate_ease_factor(current_ease, quality):
        """
        Calculate new ease factor based on quality of recall
        """
        new_ease = current_ease + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
        return max(1.3, new_ease)  # Minimum ease factor is 1.3
    
    @staticmethod
    def get_next_review_date(interval):
        """
        Calculate the next review date based on interval
        """
        return timezone.now() + timedelta(days=interval)

class DeckOptimizer:
    """
    Optimize deck selection for study sessions
    """
    
    @staticmethod
    def get_optimal_study_cards(deck, target_count=10):
        """
        Get optimal mix of cards for study session
        Priority: Due cards > New cards > Recent cards
        """
        cards = []
        
        # First, get overdue cards
        due_cards = deck.get_cards_due_for_review()[:target_count//2]
        cards.extend(due_cards)
        
        remaining_slots = target_count - len(cards)
        
        # Then, get new cards
        if remaining_slots > 0:
            new_cards = deck.get_new_cards(remaining_slots)
            cards.extend(new_cards)
        
        return cards
