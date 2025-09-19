from django import forms
from django.core.validators import MinLengthValidator, MaxLengthValidator
from .models import SentimentAnalysis, AnalysisSession


class SentimentAnalysisForm(forms.Form):
    """Form for single text sentiment analysis"""
    
    text = forms.CharField(
        strip=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'placeholder': 'Enter text to analyze sentiment (minimum 10 characters)...',
            'rows': 4,
            'maxlength': 5000,
            'id': 'sentiment-text'
        }),
        validators=[
            MinLengthValidator(10, message="Text must be at least 10 characters long."),
            MaxLengthValidator(5000, message="Text cannot exceed 5000 characters.")
        ],
        help_text="Enter the text you want to analyze for sentiment (10-5000 characters)",
        label="Text to Analyze"
    )
    
    def clean_text(self):
        """Custom validation for text field"""
        text = self.cleaned_data.get('text')
        
        if text:
            # Handle whitespace-only strings
            if not text.strip():
                raise forms.ValidationError("Please enter at least 10 meaningful characters.")
                
            # Remove excessive whitespace
            text = ' '.join(text.split())
            
            # Check for minimum meaningful content
            if len(text.strip()) < 10:
                raise forms.ValidationError("Please enter at least 10 meaningful characters.")
            
            # Basic content validation
            if text.strip().isdigit():
                raise forms.ValidationError("Please enter meaningful text, not just numbers.")
                
        return text


class BatchSentimentAnalysisForm(forms.Form):
    """Form for batch sentiment analysis of multiple texts"""
    
    texts = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'placeholder': 'Enter multiple texts separated by new lines...',
            'rows': 8,
            'id': 'batch-texts'
        }),
        help_text="Enter multiple texts, one per line (max 10 texts)",
        label="Texts to Analyze"
    )
    
    def clean_texts(self):
        """Custom validation for batch texts"""
        texts = self.cleaned_data.get('texts')
        
        # Handle empty or None values
        if not texts:
            raise forms.ValidationError("Please enter at least one text to analyze.")
            
        # Split by lines and clean
        text_list = [line.strip() for line in texts.split('\n') if line.strip()]
        
        # Validate number of texts
        if len(text_list) > 10:
            raise forms.ValidationError("Maximum 10 texts allowed per batch.")
        
        if len(text_list) < 1:
            raise forms.ValidationError("Please enter at least one text to analyze.")
        
        # Validate each text
        for i, text in enumerate(text_list, 1):
            if len(text) < 10:
                raise forms.ValidationError(f"Text #{i} must be at least 10 characters long.")
            if len(text) > 1000:
                raise forms.ValidationError(f"Text #{i} cannot exceed 1000 characters.")
                
        return text_list


class AnalysisSessionForm(forms.ModelForm):
    """Form for creating/editing analysis sessions"""
    
    class Meta:
        model = AnalysisSession
        fields = ['title', 'description']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter session title (optional)',
                'maxlength': 200
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Enter session description (optional)',
                'rows': 3
            })
        }
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Make all fields optional
        for field in self.fields.values():
            field.required = False


class SentimentFilterForm(forms.Form):
    """Form for filtering sentiment analysis results"""
    
    SENTIMENT_CHOICES = [
        ('', 'All Sentiments'),
        ('positive', 'Positive'),
        ('negative', 'Negative'),
        ('neutral', 'Neutral'),
        ('unknown', 'Unknown'),
    ]
    
    CONFIDENCE_CHOICES = [
        ('', 'All Confidence Levels'),
        ('high', 'High (80%+)'),
        ('medium', 'Medium (60-79%)'),
        ('low', 'Low (40-59%)'),
        ('very_low', 'Very Low (<40%)'),
    ]
    
    sentiment = forms.ChoiceField(
        choices=SENTIMENT_CHOICES,
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )
    
    confidence_level = forms.ChoiceField(
        choices=CONFIDENCE_CHOICES,
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )
    
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    
    search_text = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search in text content...'
        })
    )


class FeedbackForm(forms.Form):
    """Form for collecting user feedback on analysis results"""
    
    RATING_CHOICES = [
        (5, 'Excellent'),
        (4, 'Good'),
        (3, 'Average'),
        (2, 'Poor'),
        (1, 'Very Poor'),
    ]
    
    analysis_id = forms.IntegerField(widget=forms.HiddenInput())
    
    rating = forms.ChoiceField(
        choices=RATING_CHOICES,
        widget=forms.RadioSelect(attrs={
            'class': 'form-check-input'
        }),
        label="How accurate was this analysis?"
    )
    
    comments = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'placeholder': 'Optional comments about the analysis...',
            'rows': 3
        }),
        label="Additional Comments"
    ) 