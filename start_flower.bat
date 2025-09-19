@echo off
echo Starting Flower monitoring...
celery -A sentiment_analyzer flower --port=5555
pause