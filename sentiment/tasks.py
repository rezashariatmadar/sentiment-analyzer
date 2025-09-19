from celery import shared_task, current_task
from celery.exceptions import Retry
from django.core.cache import cache
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
import time
import json
import logging

from .models import SentimentAnalysis, AnalysisSession
from .services import GeminiSentimentAnalyzer

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def analyze_sentiment_task(self, text, user_id=None, session_id=None, ip_address=None):
    """
    Asynchronous sentiment analysis task
    
    Args:
        text (str): Text to analyze
        user_id (int, optional): User ID who requested analysis
        session_id (str, optional): Session ID to group analyses
        ip_address (str, optional): Client IP address
    
    Returns:
        dict: Analysis result with analysis ID
    """
    try:
        # Update task state
        self.update_state(
            state='PROGRESS',
            meta={'status': 'Starting sentiment analysis...', 'progress': 10}
        )
        
        # Initialize analyzer
        analyzer = GeminiSentimentAnalyzer()
        
        # Update progress
        self.update_state(
            state='PROGRESS',
            meta={'status': 'Calling Gemini API...', 'progress': 30}
        )
        
        # Perform analysis
        start_time = time.time()
        result = analyzer.analyze_sentiment(text)
        processing_time = time.time() - start_time
        
        # Update progress
        self.update_state(
            state='PROGRESS',
            meta={'status': 'Processing API response...', 'progress': 70}
        )
        
        if result['success']:
            # Get user and session objects
            user = None
            if user_id:
                try:
                    user = User.objects.get(id=user_id)
                except User.DoesNotExist:
                    pass
            
            session = None
            if session_id:
                try:
                    session = AnalysisSession.objects.get(session_id=session_id)
                except AnalysisSession.DoesNotExist:
                    pass
            
            # Save to database
            analysis_data = result['analysis']
            sentiment_analysis = SentimentAnalysis.objects.create(
                text=text,
                sentiment=analysis_data.get('sentiment', 'unknown'),
                confidence=analysis_data.get('confidence', 0.0),
                explanation=analysis_data.get('explanation', ''),
                key_phrases=analysis_data.get('key_phrases', []),
                emotions=analysis_data.get('emotions', []),
                user=user,
                session=session,
                ip_address=ip_address,
                raw_response=result.get('raw_response', ''),
                token_usage=result.get('token_usage', {}),
                processing_time=processing_time
            )
            
            # Invalidate caches
            cache.delete('recent_analyses')
            cache.delete('home_stats')
            
            # Update final progress
            self.update_state(
                state='SUCCESS',
                meta={
                    'status': 'Analysis completed successfully!',
                    'progress': 100,
                    'analysis_id': sentiment_analysis.id,
                    'sentiment': sentiment_analysis.sentiment,
                    'confidence': sentiment_analysis.confidence
                }
            )
            
            return {
                'success': True,
                'analysis_id': sentiment_analysis.id,
                'sentiment': sentiment_analysis.sentiment,
                'confidence': sentiment_analysis.confidence,
                'processing_time': processing_time
            }
        else:
            # Analysis failed
            error_msg = result.get('error', 'Unknown error occurred')
            logger.error(f"Sentiment analysis failed: {error_msg}")
            
            self.update_state(
                state='FAILURE',
                meta={'status': f'Analysis failed: {error_msg}', 'error': error_msg}
            )
            
            return {
                'success': False,
                'error': error_msg
            }
            
    except Exception as exc:
        logger.error(f"Task failed with exception: {exc}")
        
        # Retry logic
        if self.request.retries < self.max_retries:
            logger.info(f"Retrying task (attempt {self.request.retries + 1}/{self.max_retries})")
            raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))
        
        # Final failure
        self.update_state(
            state='FAILURE',
            meta={'status': f'Task failed after {self.max_retries} retries: {str(exc)}', 'error': str(exc)}
        )
        
        return {
            'success': False,
            'error': f'Task failed: {str(exc)}'
        }


@shared_task(bind=True, max_retries=2)
def batch_analyze_task(self, texts, user_id=None, session_id=None, ip_address=None):
    """
    Asynchronous batch sentiment analysis task
    
    Args:
        texts (list): List of texts to analyze
        user_id (int, optional): User ID who requested analysis
        session_id (str, optional): Session ID to group analyses
        ip_address (str, optional): Client IP address
    
    Returns:
        dict: Batch analysis results
    """
    try:
        total_texts = len(texts)
        completed = 0
        results = []
        failed = []
        
        # Update initial state
        self.update_state(
            state='PROGRESS',
            meta={
                'status': f'Starting batch analysis of {total_texts} texts...',
                'progress': 0,
                'completed': 0,
                'total': total_texts,
                'failed': 0
            }
        )
        
        # Get user and session objects
        user = None
        if user_id:
            try:
                user = User.objects.get(id=user_id)
            except User.DoesNotExist:
                pass
        
        session = None
        if session_id:
            try:
                session = AnalysisSession.objects.get(session_id=session_id)
            except AnalysisSession.DoesNotExist:
                # Create new session for batch
                session = AnalysisSession.objects.create(
                    session_id=session_id,
                    title=f"Batch Analysis - {timezone.now().strftime('%Y-%m-%d %H:%M')}",
                    description=f"Batch processing of {total_texts} texts",
                    user=user
                )
        
        # Initialize analyzer
        analyzer = GeminiSentimentAnalyzer()
        
        # Process each text
        for i, text in enumerate(texts, 1):
            try:
                # Update progress
                progress = int((i / total_texts) * 90)  # Reserve 10% for final processing
                self.update_state(
                    state='PROGRESS',
                    meta={
                        'status': f'Analyzing text {i} of {total_texts}...',
                        'progress': progress,
                        'completed': completed,
                        'total': total_texts,
                        'failed': len(failed)
                    }
                )
                
                # Perform analysis
                start_time = time.time()
                result = analyzer.analyze_sentiment(text)
                processing_time = time.time() - start_time
                
                if result['success']:
                    # Save successful analysis
                    analysis_data = result['analysis']
                    sentiment_analysis = SentimentAnalysis.objects.create(
                        text=text,
                        sentiment=analysis_data.get('sentiment', 'unknown'),
                        confidence=analysis_data.get('confidence', 0.0),
                        explanation=analysis_data.get('explanation', ''),
                        key_phrases=analysis_data.get('key_phrases', []),
                        emotions=analysis_data.get('emotions', []),
                        user=user,
                        session=session,
                        ip_address=ip_address,
                        raw_response=result.get('raw_response', ''),
                        token_usage=result.get('token_usage', {}),
                        processing_time=processing_time
                    )
                    
                    results.append({
                        'text': text[:100] + '...' if len(text) > 100 else text,
                        'sentiment': sentiment_analysis.sentiment,
                        'confidence': sentiment_analysis.confidence,
                        'analysis_id': sentiment_analysis.id
                    })
                    completed += 1
                else:
                    # Record failed analysis
                    failed.append({
                        'text': text[:100] + '...' if len(text) > 100 else text,
                        'error': result.get('error', 'Unknown error')
                    })
                    
            except Exception as e:
                logger.error(f"Error processing text {i}: {e}")
                failed.append({
                    'text': text[:100] + '...' if len(text) > 100 else text,
                    'error': str(e)
                })
        
        # Invalidate caches
        cache.delete('recent_analyses')
        cache.delete('home_stats')
        
        # Final state update
        success_rate = (completed / total_texts) * 100 if total_texts > 0 else 0
        
        self.update_state(
            state='SUCCESS',
            meta={
                'status': f'Batch analysis completed! {completed}/{total_texts} successful',
                'progress': 100,
                'completed': completed,
                'total': total_texts,
                'failed': len(failed),
                'success_rate': success_rate,
                'session_id': session.session_id if session else None
            }
        )
        
        return {
            'success': True,
            'completed': completed,
            'total': total_texts,
            'failed': len(failed),
            'success_rate': success_rate,
            'results': results,
            'failed_analyses': failed,
            'session_id': session.session_id if session else None
        }
        
    except Exception as exc:
        logger.error(f"Batch analysis task failed: {exc}")
        
        if self.request.retries < self.max_retries:
            raise self.retry(exc=exc, countdown=120)
        
        self.update_state(
            state='FAILURE',
            meta={'status': f'Batch analysis failed: {str(exc)}', 'error': str(exc)}
        )
        
        return {
            'success': False,
            'error': str(exc)
        }


@shared_task
def cleanup_old_analyses():
    """
    Periodic task to clean up old analysis records
    """
    try:
        # Delete analyses older than 90 days
        cutoff_date = timezone.now() - timedelta(days=90)
        deleted_count = SentimentAnalysis.objects.filter(created_at__lt=cutoff_date).count()
        
        if deleted_count > 0:
            SentimentAnalysis.objects.filter(created_at__lt=cutoff_date).delete()
            logger.info(f"Cleaned up {deleted_count} old analysis records")
        
        # Clean up empty sessions
        empty_sessions = AnalysisSession.objects.filter(analyses__isnull=True)
        empty_count = empty_sessions.count()
        if empty_count > 0:
            empty_sessions.delete()
            logger.info(f"Cleaned up {empty_count} empty sessions")
        
        # Invalidate caches
        cache.delete('recent_analyses')
        cache.delete('home_stats')
        
        return {
            'success': True,
            'deleted_analyses': deleted_count,
            'deleted_sessions': empty_count
        }
        
    except Exception as e:
        logger.error(f"Cleanup task failed: {e}")
        return {
            'success': False,
            'error': str(e)
        }


@shared_task
def generate_analytics_report():
    """
    Generate analytics report for sentiment analysis
    """
    try:
        from django.db.models import Count, Avg
        from datetime import datetime, timedelta
        
        # Get statistics for the last 30 days
        thirty_days_ago = timezone.now() - timedelta(days=30)
        
        stats = SentimentAnalysis.objects.filter(
            created_at__gte=thirty_days_ago
        ).aggregate(
            total=Count('id'),
            positive=Count('id', filter=models.Q(sentiment='positive')),
            negative=Count('id', filter=models.Q(sentiment='negative')),
            neutral=Count('id', filter=models.Q(sentiment='neutral')),
            avg_confidence=Avg('confidence')
        )
        
        # Cache the report
        cache.set('analytics_report', stats, 3600 * 24)  # Cache for 24 hours
        
        logger.info(f"Generated analytics report: {stats}")
        
        return {
            'success': True,
            'report': stats
        }
        
    except Exception as e:
        logger.error(f"Analytics report generation failed: {e}")
        return {
            'success': False,
            'error': str(e)
        } 