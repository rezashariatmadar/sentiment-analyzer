from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
import json


class SentimentAnalysis(models.Model):
    """Model to store sentiment analysis results"""
    
    SENTIMENT_CHOICES = [
        ('positive', 'Positive'),
        ('negative', 'Negative'),
        ('neutral', 'Neutral'),
        ('unknown', 'Unknown'),
    ]
    
    # Basic fields
    text = models.TextField(help_text="Original text that was analyzed")
    sentiment = models.CharField(
        max_length=10, 
        choices=SENTIMENT_CHOICES,
        default='unknown',
        help_text="Detected sentiment"
    )
    confidence = models.FloatField(
        default=0.0,
        help_text="Confidence score (0.0 to 1.0)"
    )
    explanation = models.TextField(
        blank=True,
        help_text="AI explanation of the sentiment analysis"
    )
    
    # Additional analysis data
    key_phrases = models.JSONField(
        default=list,
        blank=True,
        help_text="Important phrases identified in the text"
    )
    emotions = models.JSONField(
        default=list,
        blank=True,
        help_text="Specific emotions detected"
    )
    
    # Metadata
    created_at = models.DateTimeField(default=timezone.now)
    user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        help_text="User who requested the analysis"
    )
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        help_text="IP address of the request"
    )
    
    # API response data
    raw_response = models.TextField(
        blank=True,
        help_text="Raw response from Gemini API"
    )
    token_usage = models.JSONField(
        default=dict,
        blank=True,
        help_text="Token usage statistics from API"
    )
    processing_time = models.FloatField(
        null=True,
        blank=True,
        help_text="Time taken to process the request (seconds)"
    )
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = "Sentiment Analysis"
        verbose_name_plural = "Sentiment Analyses"
        indexes = [
            models.Index(fields=['-created_at']),
            models.Index(fields=['sentiment']),
            models.Index(fields=['confidence']),
            models.Index(fields=['user']),
            models.Index(fields=['sentiment', '-created_at']),
        ]
        
    def __str__(self):
        return f"{self.sentiment.title()} ({self.confidence:.2f}) - {self.text[:50]}..."
    
    @property
    def confidence_percentage(self):
        """Return confidence as percentage"""
        return round(self.confidence * 100, 1)
    
    @property
    def text_preview(self):
        """Return a short preview of the text"""
        return self.text[:100] + "..." if len(self.text) > 100 else self.text
    
    def get_sentiment_color(self):
        """Return CSS color class for sentiment"""
        color_map = {
            'positive': 'success',
            'negative': 'danger', 
            'neutral': 'secondary',
            'unknown': 'warning'
        }
        return color_map.get(self.sentiment, 'secondary')
    
    def get_confidence_level(self):
        """Return human-readable confidence level"""
        if self.confidence >= 0.8:
            return "High"
        elif self.confidence >= 0.6:
            return "Medium"
        elif self.confidence >= 0.4:
            return "Low"
        else:
            return "Very Low"


class AnalysisSession(models.Model):
    """Model to group related analyses in a session"""
    
    session_id = models.CharField(max_length=100, unique=True)
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )
    created_at = models.DateTimeField(default=timezone.now)
    title = models.CharField(
        max_length=200,
        blank=True,
        help_text="Optional title for the analysis session"
    )
    description = models.TextField(
        blank=True,
        help_text="Optional description of the analysis session"
    )
    
    class Meta:
        ordering = ['-created_at']
        
    def __str__(self):
        return f"Session {self.session_id} - {self.title or 'Untitled'}"
    
    @property
    def analysis_count(self):
        """Return number of analyses in this session"""
        return self.analyses.count()
    
    def get_sentiment_summary(self):
        """Return summary of sentiments in this session"""
        analyses = self.analyses.all()
        if not analyses:
            return {}
            
        summary = {}
        for analysis in analyses:
            sentiment = analysis.sentiment
            if sentiment in summary:
                summary[sentiment] += 1
            else:
                summary[sentiment] = 1
                
        return summary


# Add reverse relation to SentimentAnalysis
SentimentAnalysis.add_to_class(
    'session',
    models.ForeignKey(
        AnalysisSession,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='analyses'
    )
)
