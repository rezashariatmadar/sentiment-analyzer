from django.urls import path
from django.shortcuts import render
from . import views

app_name = 'sentiment'

urlpatterns = [
    # Main pages
    path('', views.home, name='home'),
    path('analyze/', views.analyze_sentiment, name='analyze'),
    path('batch/', views.batch_analyze, name='batch_analyze'),
    
    # Results and details
    path('result/<int:analysis_id>/', views.analysis_result, name='result'),
    path('session/<str:session_id>/', views.session_detail, name='session_detail'),
    path('list/', views.AnalysisListView.as_view(), name='analysis_list'),
    
    # API test page
    path('api-test/', lambda request: render(request, 'sentiment/api_test.html'), name='api_test'),
    
    # AJAX endpoints
    path('feedback/', views.submit_feedback, name='submit_feedback'),
    
    # API endpoints
    path('api/analyze/', views.api_analyze, name='api_analyze'),
    
    # Async processing URLs
    path('analyze-async/', views.analyze_async, name='analyze_async'),
    path('batch-async/', views.batch_analyze_async, name='batch_analyze_async'),
    path('task-progress/<str:task_id>/', views.task_progress, name='task_progress'),
    path('api/analyze-async/', views.api_analyze_async, name='api_analyze_async'),
    path('api/task-status/<str:task_id>/', views.api_task_status, name='api_task_status'),
] 