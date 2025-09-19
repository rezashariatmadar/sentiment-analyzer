#!/bin/bash
# Flower Monitoring Startup Script
echo "Starting Flower monitoring..."
celery -A sentiment_analyzer flower --port=5555
