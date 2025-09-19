#!/usr/bin/env python3
"""
Setup script for Celery with RabbitMQ
This script helps set up the required services for async processing
"""

import os
import sys
import subprocess
import platform
from pathlib import Path

def print_header(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")

def print_step(step, description):
    print(f"\n🔧 Step {step}: {description}")
    print("-" * 50)

def run_command(command, description="", check=True):
    """Run a shell command and return the result"""
    print(f"Running: {command}")
    try:
        result = subprocess.run(command, shell=True, check=check, 
                              capture_output=True, text=True)
        if result.stdout:
            print(f"✅ {description}")
            print(result.stdout)
        return result.returncode == 0
    except subprocess.CalledProcessError as e:
        print(f"❌ Error: {e}")
        if e.stderr:
            print(f"Error output: {e.stderr}")
        return False

def check_service_status(service_name, command):
    """Check if a service is running"""
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True)
        return result.returncode == 0
    except:
        return False

def main():
    print_header("🚀 Celery + RabbitMQ Setup for Django Sentiment Analysis")
    
    system = platform.system().lower()
    print(f"Detected OS: {platform.system()}")
    
    # Step 1: Check Python and Django
    print_step(1, "Checking Python and Django installation")
    
    if not run_command("python --version", "Python is installed"):
        print("❌ Python not found. Please install Python 3.8+")
        return False
    
    if not run_command("python -c \"import django; print(f'Django {django.get_version()}')\"", "Django is installed"):
        print("❌ Django not found. Please install Django")
        return False
    
    # Step 2: Install RabbitMQ
    print_step(2, "Installing RabbitMQ")
    
    if system == "windows":
        print("For Windows:")
        print("1. Download RabbitMQ from: https://www.rabbitmq.com/install-windows.html")
        print("2. Install Erlang/OTP first, then RabbitMQ")
        print("3. Enable RabbitMQ Management Plugin:")
        print("   rabbitmq-plugins enable rabbitmq_management")
        print("4. Start RabbitMQ service")
        
    elif system == "darwin":  # macOS
        print("Installing RabbitMQ on macOS...")
        if run_command("brew --version", check=False):
            run_command("brew install rabbitmq", "RabbitMQ installed via Homebrew")
            run_command("brew services start rabbitmq", "RabbitMQ service started")
        else:
            print("Please install Homebrew first, then run: brew install rabbitmq")
            
    elif system == "linux":
        print("Installing RabbitMQ on Linux...")
        # Try different package managers
        if run_command("which apt", check=False):
            run_command("sudo apt update", check=False)
            run_command("sudo apt install -y rabbitmq-server", "RabbitMQ installed via apt")
            run_command("sudo systemctl start rabbitmq-server", "RabbitMQ service started")
            run_command("sudo systemctl enable rabbitmq-server", "RabbitMQ enabled for startup")
        elif run_command("which yum", check=False):
            run_command("sudo yum install -y rabbitmq-server", "RabbitMQ installed via yum")
            run_command("sudo systemctl start rabbitmq-server", "RabbitMQ service started")
        else:
            print("Please install RabbitMQ manually for your Linux distribution")
    
    # Step 3: Install Redis (optional, for caching)
    print_step(3, "Installing Redis (for caching)")
    
    if system == "windows":
        print("For Windows, download Redis from: https://github.com/microsoftarchive/redis/releases")
    elif system == "darwin":
        if run_command("brew --version", check=False):
            run_command("brew install redis", "Redis installed via Homebrew")
            run_command("brew services start redis", "Redis service started")
    elif system == "linux":
        if run_command("which apt", check=False):
            run_command("sudo apt install -y redis-server", "Redis installed via apt")
            run_command("sudo systemctl start redis-server", "Redis service started")
    
    # Step 4: Install Python dependencies
    print_step(4, "Installing Python dependencies")
    
    run_command("pip install celery==5.3.4", "Celery installed")
    run_command("pip install kombu==5.3.4", "Kombu installed")
    run_command("pip install django-celery-beat==2.5.0", "Django Celery Beat installed")
    run_command("pip install django-celery-results==2.5.1", "Django Celery Results installed")
    run_command("pip install flower==2.0.1", "Flower monitoring installed")
    run_command("pip install django-redis==5.4.0", "Django Redis installed")
    run_command("pip install redis==5.0.1", "Redis Python client installed")
    
    # Step 5: Run Django migrations
    print_step(5, "Running Django migrations")
    
    run_command("python manage.py makemigrations", "Migrations created")
    run_command("python manage.py migrate", "Database migrated")
    
    # Step 6: Check service status
    print_step(6, "Checking service status")
    
    rabbitmq_running = False
    redis_running = False
    
    if system == "windows":
        rabbitmq_running = check_service_status("RabbitMQ", "sc query RabbitMQ")
        redis_running = check_service_status("Redis", "sc query Redis")
    else:
        rabbitmq_running = check_service_status("RabbitMQ", "pgrep rabbitmq")
        redis_running = check_service_status("Redis", "pgrep redis")
    
    print(f"RabbitMQ Status: {'✅ Running' if rabbitmq_running else '❌ Not Running'}")
    print(f"Redis Status: {'✅ Running' if redis_running else '❌ Not Running'}")
    
    # Step 7: Create startup scripts
    print_step(7, "Creating startup scripts")
    
    # Create celery worker script
    worker_script = """#!/bin/bash
# Celery Worker Startup Script
echo "Starting Celery Worker..."
celery -A sentiment_analyzer worker --loglevel=info --concurrency=4
"""
    
    with open("start_celery_worker.sh", "w") as f:
        f.write(worker_script)
    
    if system != "windows":
        os.chmod("start_celery_worker.sh", 0o755)
    
    # Create celery beat script
    beat_script = """#!/bin/bash
# Celery Beat Startup Script
echo "Starting Celery Beat..."
celery -A sentiment_analyzer beat --loglevel=info --scheduler django_celery_beat.schedulers:DatabaseScheduler
"""
    
    with open("start_celery_beat.sh", "w") as f:
        f.write(beat_script)
    
    if system != "windows":
        os.chmod("start_celery_beat.sh", 0o755)
    
    # Create flower monitoring script
    flower_script = """#!/bin/bash
# Flower Monitoring Startup Script
echo "Starting Flower monitoring..."
celery -A sentiment_analyzer flower --port=5555
"""
    
    with open("start_flower.sh", "w") as f:
        f.write(flower_script)
    
    if system != "windows":
        os.chmod("start_flower.sh", 0o755)
    
    # Create Windows batch files
    if system == "windows":
        with open("start_celery_worker.bat", "w") as f:
            f.write("@echo off\necho Starting Celery Worker...\ncelery -A sentiment_analyzer worker --loglevel=info --concurrency=4\npause")
        
        with open("start_celery_beat.bat", "w") as f:
            f.write("@echo off\necho Starting Celery Beat...\ncelery -A sentiment_analyzer beat --loglevel=info --scheduler django_celery_beat.schedulers:DatabaseScheduler\npause")
        
        with open("start_flower.bat", "w") as f:
            f.write("@echo off\necho Starting Flower monitoring...\ncelery -A sentiment_analyzer flower --port=5555\npause")
    
    # Final instructions
    print_header("🎉 Setup Complete!")
    
    print("\n📋 Next Steps:")
    print("1. Make sure RabbitMQ is running:")
    if system == "windows":
        print("   - Check Windows Services or run: rabbitmq-server")
    else:
        print("   - sudo systemctl status rabbitmq-server")
    
    print("\n2. Start Celery worker:")
    if system == "windows":
        print("   - Run: start_celery_worker.bat")
    else:
        print("   - Run: ./start_celery_worker.sh")
    
    print("\n3. Start Celery beat (for periodic tasks):")
    if system == "windows":
        print("   - Run: start_celery_beat.bat")
    else:
        print("   - Run: ./start_celery_beat.sh")
    
    print("\n4. Start Flower monitoring (optional):")
    if system == "windows":
        print("   - Run: start_flower.bat")
    else:
        print("   - Run: ./start_flower.sh")
    print("   - Open: http://localhost:5555")
    
    print("\n5. Test async functionality:")
    print("   - Visit: http://localhost:8000/analyze-async/")
    print("   - Visit: http://localhost:8000/batch-async/")
    
    print("\n🔗 Useful URLs:")
    print("   - RabbitMQ Management: http://localhost:15672/ (guest/guest)")
    print("   - Flower Monitoring: http://localhost:5555/")
    print("   - Django App: http://localhost:8000/")
    
    print(f"\n✅ Setup completed successfully!")
    print("Your Django Sentiment Analysis app is now ready for async processing! 🚀")

if __name__ == "__main__":
    main() 