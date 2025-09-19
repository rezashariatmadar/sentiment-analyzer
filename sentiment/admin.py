from django.contrib import admin
from django.utils.html import format_html
from .models import SentimentAnalysis, AnalysisSession


@admin.register(SentimentAnalysis)
class SentimentAnalysisAdmin(admin.ModelAdmin):
    list_display = [
        'id', 
        'text_preview', 
        'sentiment_badge', 
        'confidence_percentage', 
        'user', 
        'created_at',
        'processing_time'
    ]
    list_filter = [
        'sentiment', 
        'created_at', 
        'confidence'
    ]
    search_fields = [
        'text', 
        'explanation', 
        'user__username'
    ]
    readonly_fields = [
        'created_at', 
        'processing_time', 
        'token_usage',
        'raw_response'
    ]
    ordering = ['-created_at']
    list_per_page = 25
    
    fieldsets = (
        ('Text Analysis', {
            'fields': ('text', 'sentiment', 'confidence', 'explanation')
        }),
        ('AI Analysis Details', {
            'fields': ('key_phrases', 'emotions'),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('user', 'session', 'ip_address', 'created_at', 'processing_time'),
            'classes': ('collapse',)
        }),
        ('Technical Details', {
            'fields': ('raw_response', 'token_usage'),
            'classes': ('collapse',)
        }),
    )
    
    def sentiment_badge(self, obj):
        colors = {
            'positive': 'success',
            'negative': 'danger',
            'neutral': 'secondary',
            'unknown': 'warning'
        }
        color = colors.get(obj.sentiment, 'secondary')
        return format_html(
            '<span class="badge bg-{}">{}</span>',
            color,
            obj.sentiment.title()
        )
    sentiment_badge.short_description = 'Sentiment'
    
    def text_preview(self, obj):
        return obj.text_preview
    text_preview.short_description = 'Text Preview'


@admin.register(AnalysisSession)
class AnalysisSessionAdmin(admin.ModelAdmin):
    list_display = [
        'session_id',
        'title',
        'user',
        'analysis_count',
        'created_at'
    ]
    list_filter = [
        'created_at',
        'user'
    ]
    search_fields = [
        'session_id',
        'title',
        'description',
        'user__username'
    ]
    readonly_fields = [
        'session_id',
        'created_at',
        'analysis_count'
    ]
    ordering = ['-created_at']
    
    def analysis_count(self, obj):
        return obj.analysis_count
    analysis_count.short_description = 'Number of Analyses'
