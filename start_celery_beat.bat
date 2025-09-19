@echo off
echo Starting Celery Beat...
celery -A sentiment_analyzer beat --loglevel=info --scheduler django_celery_beat.schedulers:DatabaseScheduler
pause