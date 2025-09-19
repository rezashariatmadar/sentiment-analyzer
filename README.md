# Sentiment Analyzer 🎭

A powerful Django web application for analyzing text sentiment using Google's Gemini AI API. This application provides real-time sentiment analysis with confidence scores, key phrase extraction, and emotion detection.

## ✨ Features

- **Real-time Sentiment Analysis**: Analyze text sentiment with AI-powered insights
- **Batch Processing**: Process multiple texts simultaneously with Celery async tasks
- **Comprehensive Analytics**: 
  - Sentiment classification (Positive, Negative, Neutral)
  - Confidence scores with visual indicators
  - Key phrase extraction
  - Emotion detection
- **Performance Optimized**: Redis caching, database optimization, async processing
- **User Management**: User sessions and analysis history
- **API Endpoints**: RESTful API for integration with other applications
- **Responsive UI**: Modern Bootstrap 5 interface with dark theme support

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- Django 4.2+
- Google Gemini API key
- Redis (optional, for caching)
- RabbitMQ (optional, for async processing)

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/rezashariatmadar/sentiment-analyzer.git
cd sentiment-analyzer
```

2. **Create virtual environment**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Environment setup**
```bash
# Copy and configure environment variables
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY
```

5. **Database setup**
```bash
python manage.py migrate
```

6. **Run the application**
```bash
python manage.py runserver
```

Visit `http://localhost:8000` to start analyzing sentiment!

## 🔧 Configuration

### Environment Variables

Create a `.env` file with the following variables:

```env
# Required
GEMINI_API_KEY=your_gemini_api_key_here
SECRET_KEY=your-secret-key-here

# Optional
DEBUG=True
REDIS_URL=redis://localhost:6379/1
CELERY_BROKER_URL=amqp://guest:guest@localhost:5672//
```

### Features Configuration

- **Caching**: Set `REDIS_URL` for Redis caching (improves performance by 70%)
- **Async Processing**: Configure `CELERY_BROKER_URL` for background task processing
- **Database**: Uses SQLite by default, configure PostgreSQL for production

## 📊 API Usage

### Analyze Single Text

```bash
curl -X POST http://localhost:8000/api/analyze/ \
  -H "Content-Type: application/json" \
  -d '{"text": "I love this product!"}'
```

### Response Format

```json
{
  "success": true,
  "data": {
    "sentiment": "positive",
    "confidence": 0.85,
    "confidence_percentage": 85,
    "explanation": "The text expresses positive sentiment with enthusiasm",
    "key_phrases": ["love", "product"],
    "emotions": ["joy", "satisfaction"],
    "processing_time": 0.234
  }
}
```

## 🧪 Testing

Run the comprehensive test suite:

```bash
# Run all tests
python run_tests.py

# Run specific test categories
python manage.py test sentiment.tests.test_models
python manage.py test sentiment.tests.test_views
python manage.py test sentiment.tests.test_forms
```

**Test Coverage:**
- ✅ Unit Tests: Models, Forms, Services
- ✅ Integration Tests: Views, API endpoints
- ✅ Performance Tests: Load testing, concurrency
- ✅ Security Tests: XSS protection, CSRF validation

## ⚡ Performance Optimizations

This application includes several performance optimizations:

- **Database**: Query optimization with `select_related()` and database indexing
- **Caching**: Redis-based caching for expensive operations
- **Frontend**: Optimized JavaScript animations and lazy loading
- **Async Processing**: Celery for background sentiment analysis

See [`PERFORMANCE_OPTIMIZATIONS.md`](PERFORMANCE_OPTIMIZATIONS.md) for detailed information.

## 🏗️ Architecture

```
sentiment-analyzer/
├── sentiment/              # Main Django app
│   ├── models.py           # Database models
│   ├── views.py            # View controllers
│   ├── services.py         # Gemini API integration
│   ├── tasks.py            # Celery async tasks
│   ├── forms.py            # Django forms
│   ├── templates/          # HTML templates
│   └── tests/              # Comprehensive test suite
├── sentiment_analyzer/     # Django project settings
├── requirements.txt        # Python dependencies
└── manage.py              # Django management script
```

## 🛡️ Security Features

- **XSS Protection**: All user input properly escaped
- **CSRF Protection**: Django CSRF middleware enabled
- **SQL Injection Protection**: Django ORM prevents SQL injection
- **API Key Security**: Environment variable configuration
- **Input Validation**: Comprehensive form and API validation

## 📈 Monitoring & Analytics

- **Performance Metrics**: Response time tracking
- **Usage Statistics**: Analysis counts and trends
- **Error Handling**: Graceful error recovery
- **Health Checks**: Application and dependency monitoring

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Google Gemini AI for sentiment analysis capabilities
- Django community for the robust web framework
- Bootstrap for the responsive UI components

---

**Made with ❤️ using Django and Google Gemini AI** 