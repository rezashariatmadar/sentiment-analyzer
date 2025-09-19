from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponseRedirect
from django.contrib import messages
from django.core.paginator import Paginator
from django.core.cache import cache
from django.db.models import Q, Count, Avg
from django.views.generic import ListView, DetailView
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.views.decorators.cache import cache_page
from celery.result import AsyncResult
import json
import time
import uuid

from .models import SentimentAnalysis, AnalysisSession
from .forms import (
    SentimentAnalysisForm, 
    BatchSentimentAnalysisForm, 
    AnalysisSessionForm,
    SentimentFilterForm,
    FeedbackForm
)
from .services import GeminiSentimentAnalyzer
from .tasks import analyze_sentiment_task, batch_analyze_task


def get_client_ip(request):
    """Get client IP address from request"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def home(request):
    """Home page with sentiment analysis form"""
    form = SentimentAnalysisForm()
    
    # Cache recent analyses for 5 minutes (with fallback if cache unavailable)
    recent_analyses = None
    try:
        recent_analyses = cache.get('recent_analyses')
    except Exception:
        # Cache backend unavailable, skip caching
        pass
        
    if recent_analyses is None:
        recent_analyses = SentimentAnalysis.objects.select_related('session').only(
            'id', 'text', 'sentiment', 'confidence', 'created_at', 'session_id'
        ).order_by('-created_at')[:5]
        try:
            cache.set('recent_analyses', recent_analyses, 300)  # 5 minutes
        except Exception:
            # Cache backend unavailable, continue without caching
            pass
    
    # Cache statistics for 10 minutes (with fallback if cache unavailable)
    stats = None
    try:
        stats = cache.get('home_stats')
    except Exception:
        # Cache backend unavailable, skip caching
        pass
        
    if stats is None:
        stats = SentimentAnalysis.objects.aggregate(
            total_analyses=Count('id'),
            positive_count=Count('id', filter=Q(sentiment='positive')),
            negative_count=Count('id', filter=Q(sentiment='negative')),
            neutral_count=Count('id', filter=Q(sentiment='neutral'))
        )
        try:
            cache.set('home_stats', stats, 600)  # 10 minutes
        except Exception:
            # Cache backend unavailable, continue without caching
            pass
    
    context = {
        'form': form,
        'recent_analyses': recent_analyses,
        'stats': stats,
    }
    return render(request, 'sentiment/home.html', context)


def analyze_sentiment(request):
    """Handle single text sentiment analysis"""
    if request.method == 'POST':
        form = SentimentAnalysisForm(request.POST)
        
        if form.is_valid():
            text = form.cleaned_data['text']
            
            # Initialize analyzer and track processing time
            analyzer = GeminiSentimentAnalyzer()
            start_time = time.time()
            
            try:
                # Perform analysis
                result = analyzer.analyze_sentiment(text)
                processing_time = time.time() - start_time
                
                if result['success']:
                    analysis_data = result['analysis']
                    
                    # Create SentimentAnalysis object
                    sentiment_analysis = SentimentAnalysis.objects.create(
                        text=text,
                        sentiment=analysis_data.get('sentiment', 'unknown'),
                        confidence=analysis_data.get('confidence', 0.0),
                        explanation=analysis_data.get('explanation', ''),
                        key_phrases=analysis_data.get('key_phrases', []),
                        emotions=analysis_data.get('emotions', []),
                        user=request.user if request.user.is_authenticated else None,
                        ip_address=get_client_ip(request),
                        raw_response=result.get('raw_response', ''),
                        token_usage=result.get('token_usage', {}),
                        processing_time=processing_time
                    )
                    
                    # Invalidate relevant caches (with fallback if cache unavailable)
                    try:
                        cache.delete('recent_analyses')
                        cache.delete('home_stats')
                    except Exception:
                        # Cache backend unavailable, continue without invalidation
                        pass
                    
                    messages.success(request, 'Sentiment analysis completed successfully!')
                    return redirect('sentiment:result', analysis_id=sentiment_analysis.id)
                    
                else:
                    messages.error(request, f'Analysis failed: {result.get("error", "Unknown error")}')
                    
            except Exception as e:
                messages.error(request, f'An error occurred during analysis: {str(e)}')
                
        else:
            messages.error(request, 'Please correct the errors in the form.')
    
    else:
        form = SentimentAnalysisForm()
    
    return render(request, 'sentiment/analyze.html', {'form': form})


def batch_analyze(request):
    """Handle batch sentiment analysis"""
    if request.method == 'POST':
        form = BatchSentimentAnalysisForm(request.POST)
        
        if form.is_valid():
            texts = form.cleaned_data['texts']
            
            # Create analysis session
            session = AnalysisSession.objects.create(
                session_id=str(uuid.uuid4()),
                user=request.user if request.user.is_authenticated else None,
                title=f'Batch Analysis - {len(texts)} texts'
            )
            
            analyzer = GeminiSentimentAnalyzer()
            results = []
            
            for i, text in enumerate(texts, 1):
                start_time = time.time()
                
                try:
                    result = analyzer.analyze_sentiment(text)
                    processing_time = time.time() - start_time
                    
                    if result['success']:
                        analysis_data = result['analysis']
                        
                        sentiment_analysis = SentimentAnalysis.objects.create(
                            text=text,
                            sentiment=analysis_data.get('sentiment', 'unknown'),
                            confidence=analysis_data.get('confidence', 0.0),
                            explanation=analysis_data.get('explanation', ''),
                            key_phrases=analysis_data.get('key_phrases', []),
                            emotions=analysis_data.get('emotions', []),
                            session=session,
                            user=request.user if request.user.is_authenticated else None,
                            ip_address=get_client_ip(request),
                            raw_response=result.get('raw_response', ''),
                            token_usage=result.get('token_usage', {}),
                            processing_time=processing_time
                        )
                        results.append(sentiment_analysis)
                    else:
                        messages.warning(request, f'Analysis failed for text #{i}: {result.get("error", "Unknown error")}')
                        
                except Exception as e:
                    messages.warning(request, f'Error analyzing text #{i}: {str(e)}')
                    
            if results:
                messages.success(request, f'Batch analysis completed! {len(results)} out of {len(texts)} texts analyzed successfully.')
                return redirect('sentiment:session_detail', session_id=session.session_id)
            else:
                messages.error(request, 'Batch analysis failed for all texts.')
                
        else:
            messages.error(request, 'Please correct the errors in the form.')
    
    else:
        form = BatchSentimentAnalysisForm()
    
    return render(request, 'sentiment/batch_analyze.html', {'form': form})


def analysis_result(request, analysis_id):
    """Display single analysis result"""
    analysis = get_object_or_404(SentimentAnalysis, id=analysis_id)
    feedback_form = FeedbackForm(initial={'analysis_id': analysis_id})
    
    context = {
        'analysis': analysis,
        'feedback_form': feedback_form,
    }
    return render(request, 'sentiment/result.html', context)


def session_detail(request, session_id):
    """Display analysis session details"""
    session = get_object_or_404(AnalysisSession, session_id=session_id)
    analyses = session.analyses.all()
    
    # Calculate session statistics
    sentiment_summary = session.get_sentiment_summary()
    avg_confidence = analyses.aggregate(
        avg_conf=Avg('confidence')
    )['avg_conf'] or 0
    
    context = {
        'session': session,
        'analyses': analyses,
        'sentiment_summary': sentiment_summary,
        'avg_confidence': avg_confidence,
    }
    return render(request, 'sentiment/session_detail.html', context)


class AnalysisListView(ListView):
    """List view for all analyses with filtering and pagination"""
    model = SentimentAnalysis
    template_name = 'sentiment/analysis_list.html'
    context_object_name = 'analyses'
    paginate_by = 20
    
    def get_queryset(self):
        # Optimize with select_related and only() for better performance
        queryset = SentimentAnalysis.objects.select_related('user', 'session').only(
            'id', 'text', 'sentiment', 'confidence', 'created_at', 
            'key_phrases', 'emotions', 'session_id', 'user_id'
        )
        
        # Apply filters
        form = SentimentFilterForm(self.request.GET)
        if form.is_valid():
            if form.cleaned_data['sentiment']:
                queryset = queryset.filter(sentiment=form.cleaned_data['sentiment'])
                
            if form.cleaned_data['confidence_level']:
                level = form.cleaned_data['confidence_level']
                if level == 'high':
                    queryset = queryset.filter(confidence__gte=0.8)
                elif level == 'medium':
                    queryset = queryset.filter(confidence__gte=0.6, confidence__lt=0.8)
                elif level == 'low':
                    queryset = queryset.filter(confidence__gte=0.4, confidence__lt=0.6)
                elif level == 'very_low':
                    queryset = queryset.filter(confidence__lt=0.4)
                    
            if form.cleaned_data['date_from']:
                queryset = queryset.filter(created_at__date__gte=form.cleaned_data['date_from'])
                
            if form.cleaned_data['date_to']:
                queryset = queryset.filter(created_at__date__lte=form.cleaned_data['date_to'])
                
            if form.cleaned_data['search_text']:
                queryset = queryset.filter(
                    Q(text__icontains=form.cleaned_data['search_text']) |
                    Q(explanation__icontains=form.cleaned_data['search_text'])
                )
        
        return queryset.order_by('-created_at')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filter_form'] = SentimentFilterForm(self.request.GET)
        
        # Add statistics - optimized with single query
        stats_query = SentimentAnalysis.objects.aggregate(
            total=Count('id'),
            positive=Count('id', filter=Q(sentiment='positive')),
            negative=Count('id', filter=Q(sentiment='negative')), 
            neutral=Count('id', filter=Q(sentiment='neutral')),
            avg_confidence=Avg('confidence')
        )
        
        context['stats'] = {
            'total': stats_query['total'],
            'positive': stats_query['positive'],
            'negative': stats_query['negative'],
            'neutral': stats_query['neutral'],
            'avg_confidence': stats_query['avg_confidence'] or 0,
        }
        
        return context


@require_http_methods(["POST"])
def submit_feedback(request):
    """Handle feedback submission via AJAX"""
    form = FeedbackForm(request.POST)
    
    if form.is_valid():
        analysis_id = form.cleaned_data['analysis_id']
        rating = form.cleaned_data['rating']
        comments = form.cleaned_data['comments']
        
        # Here you could save feedback to a separate model
        # For now, we'll just return success
        
        return JsonResponse({
            'success': True,
            'message': 'Thank you for your feedback!'
        })
    
    return JsonResponse({
        'success': False,
        'errors': form.errors
    })


@csrf_exempt
def api_analyze(request):
    """API endpoint for sentiment analysis"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            text = data.get('text', '').strip()
            
            if not text:
                return JsonResponse({
                    'success': False,
                    'error': 'Text is required'
                }, status=400)
                
            if len(text) < 10:
                return JsonResponse({
                    'success': False,
                    'error': 'Text must be at least 10 characters long'
                }, status=400)
                
            # Perform analysis
            analyzer = GeminiSentimentAnalyzer()
            start_time = time.time()
            result = analyzer.analyze_sentiment(text)
            processing_time = time.time() - start_time
            
            if result['success']:
                analysis_data = result['analysis']
                
                # Save to database
                sentiment_analysis = SentimentAnalysis.objects.create(
                    text=text,
                    sentiment=analysis_data.get('sentiment', 'unknown'),
                    confidence=analysis_data.get('confidence', 0.0),
                    explanation=analysis_data.get('explanation', ''),
                    key_phrases=analysis_data.get('key_phrases', []),
                    emotions=analysis_data.get('emotions', []),
                    ip_address=get_client_ip(request),
                    raw_response=result.get('raw_response', ''),
                    token_usage=result.get('token_usage', {}),
                    processing_time=processing_time
                )
                
                return JsonResponse({
                    'success': True,
                    'data': {
                        'id': sentiment_analysis.id,
                        'sentiment': sentiment_analysis.sentiment,
                        'confidence': sentiment_analysis.confidence,
                        'confidence_percentage': sentiment_analysis.confidence_percentage,
                        'explanation': sentiment_analysis.explanation,
                        'key_phrases': sentiment_analysis.key_phrases,
                        'emotions': sentiment_analysis.emotions,
                        'processing_time': processing_time
                    },
                    'meta': {
                        'timestamp': sentiment_analysis.created_at.isoformat(),
                        'processing_time': processing_time
                    }
                })
            else:
                return JsonResponse({
                    'success': False,
                    'error': result.get('error', 'Analysis failed')
                }, status=500)
                
        except json.JSONDecodeError:
            return JsonResponse({
                'success': False,
                'error': 'Invalid JSON data'
            }, status=400)
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': f'Server error: {str(e)}'
            }, status=500)
    
    return JsonResponse({
        'success': False,
        'error': 'Method not allowed'
    }, status=405)


# Async Task Management Views

@csrf_exempt
def api_task_status(request, task_id):
    """API endpoint to check task status"""
    try:
        task_result = AsyncResult(task_id)
        
        response_data = {
            'task_id': task_id,
            'status': task_result.status,
            'ready': task_result.ready(),
        }
        
        if task_result.ready():
            if task_result.successful():
                response_data['result'] = task_result.result
            else:
                response_data['error'] = str(task_result.result)
        elif task_result.status == 'PROGRESS':
            response_data['progress'] = task_result.info
        
        return JsonResponse(response_data)
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@csrf_exempt
def api_analyze_async(request):
    """API endpoint for async sentiment analysis"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Only POST method allowed'}, status=405)
    
    try:
        data = json.loads(request.body)
        text = data.get('text', '').strip()
        
        if not text:
            return JsonResponse({'error': 'Text field is required'}, status=400)
        
        if len(text) < 5:
            return JsonResponse({'error': 'Text too short (minimum 5 characters)'}, status=400)
        
        # Start async task
        task = analyze_sentiment_task.delay(
            text=text,
            user_id=request.user.id if request.user.is_authenticated else None,
            ip_address=get_client_ip(request)
        )
        
        return JsonResponse({
            'success': True,
            'task_id': task.id,
            'status_url': f'/api/task-status/{task.id}/'
        })
                
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


def analyze_async(request):
    """Start async sentiment analysis"""
    if request.method == 'POST':
        form = SentimentAnalysisForm(request.POST)
        if form.is_valid():
            text = form.cleaned_data['text']
            
            # Start async task
            task = analyze_sentiment_task.delay(
                text=text,
                user_id=request.user.id if request.user.is_authenticated else None,
                ip_address=get_client_ip(request)
            )
            
            # Store task ID in session for tracking
            request.session['current_task_id'] = task.id
            
            messages.success(request, 'Analysis started! You will be redirected when complete.')
            return redirect('sentiment:task_progress', task_id=task.id)
    else:
        form = SentimentAnalysisForm()
    
    return render(request, 'sentiment/analyze_async.html', {'form': form})


def task_progress(request, task_id):
    """Show task progress page"""
    return render(request, 'sentiment/task_progress.html', {'task_id': task_id})


def batch_analyze_async(request):
    """Start async batch analysis"""
    if request.method == 'POST':
        form = BatchSentimentAnalysisForm(request.POST)
        if form.is_valid():
            texts = form.cleaned_data['texts']
            
            # Generate session ID for batch
            session_id = str(uuid.uuid4())
            
            # Start async batch task
            task = batch_analyze_task.delay(
                texts=texts,
                user_id=request.user.id if request.user.is_authenticated else None,
                session_id=session_id,
                ip_address=get_client_ip(request)
            )
            
            # Store task ID in session
            request.session['current_batch_task_id'] = task.id
            
            messages.success(request, f'Batch analysis of {len(texts)} texts started!')
            return redirect('sentiment:task_progress', task_id=task.id)
    else:
        form = BatchSentimentAnalysisForm()
    
    return render(request, 'sentiment/batch_analyze_async.html', {'form': form})
