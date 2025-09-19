#!/bin/bash
# Celery Beat Startup Script
echo "Starting Celery Beat..."
celery -A sentiment_analyzer beat --loglevel=info --scheduler django_celery_beat.schedulers:DatabaseScheduler
