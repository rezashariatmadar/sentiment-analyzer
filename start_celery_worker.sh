#!/bin/bash
# Celery Worker Startup Script
echo "Starting Celery Worker..."
celery -A sentiment_analyzer worker --loglevel=info --concurrency=4
