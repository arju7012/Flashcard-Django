from django import forms
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Submit, Row, Column
from .models import Deck, Card

class DeckForm(forms.ModelForm):
    class Meta:
        model = Deck
        fields = ['name', 'description']
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.layout = Layout(
            'name',
            'description',
            Submit('submit', 'Save Deck', css_class='btn btn-primary')
        )

class CardForm(forms.ModelForm):
    class Meta:
        model = Card
        fields = ['front', 'back']
        widgets = {
            'front': forms.Textarea(attrs={'rows': 3}),
            'back': forms.Textarea(attrs={'rows': 3}),
        }
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.layout = Layout(
            'front',
            'back',
            Submit('submit', 'Save Card', css_class='btn btn-primary')
        )

class StudyForm(forms.Form):
    QUALITY_CHOICES = [
        (1, 'Again (< 1 min)'),
        (2, 'Hard (< 6 days)'),
        (3, 'Good (normal interval)'),
        (4, 'Easy (longer interval)'),
    ]
    
    quality = forms.ChoiceField(
        choices=QUALITY_CHOICES,
        widget=forms.RadioSelect,
        label="How well did you remember this card?"
    )
