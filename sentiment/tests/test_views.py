import json
from unittest.mock import patch, Mock
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

from sentiment.models import SentimentAnalysis, AnalysisSession
from sentiment.forms import SentimentAnalysisForm, BatchSentimentAnalysisForm


class SentimentViewTests(TestCase):
    """Integration tests for sentiment analysis views"""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        
        # Mock successful API response
        self.mock_success_response = {
            'success': True,
            'analysis': {
                'sentiment': 'positive',
                'confidence': 0.85,
                'explanation': 'Test positive sentiment',
                'key_phrases': ['great', 'amazing'],
                'emotions': ['joy', 'happiness']
            },
            'raw_response': 'Mock response',
            'token_usage': {'totalTokenCount': 25}
        }

    def test_home_view_get(self):
        """Test home page loads correctly"""
        response = self.client.get(reverse('sentiment:home'))
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Sentiment Analyzer')
        self.assertContains(response, 'Quick Analysis')
        self.assertIn('form', response.context)

    def test_analyze_view_get(self):
        """Test analyze page loads correctly"""
        response = self.client.get(reverse('sentiment:analyze'))
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Text Sentiment Analysis')
        self.assertIn('form', response.context)

    @patch('sentiment.views.GeminiSentimentAnalyzer.analyze_sentiment')
    def test_analyze_view_post_valid_input(self, mock_analyze):
        """Test successful sentiment analysis with valid input"""
        mock_analyze.return_value = self.mock_success_response
        
        response = self.client.post(reverse('sentiment:analyze'), {
            'text': 'I love this amazing product!'
        })
        
        self.assertEqual(response.status_code, 302)  # Redirect to result
        
        # Check that analysis was saved
        analysis = SentimentAnalysis.objects.first()
        self.assertIsNotNone(analysis)
        self.assertEqual(analysis.text, 'I love this amazing product!')
        self.assertEqual(analysis.sentiment, 'positive')
        self.assertEqual(analysis.confidence, 0.85)

    @patch('sentiment.views.GeminiSentimentAnalyzer.analyze_sentiment')
    def test_analyze_view_post_negative_sentiment(self, mock_analyze):
        """Test negative sentiment analysis"""
        mock_analyze.return_value = {
            'success': True,
            'analysis': {
                'sentiment': 'negative',
                'confidence': 0.75,
                'explanation': 'Negative sentiment detected',
                'key_phrases': ['terrible', 'awful'],
                'emotions': ['anger', 'disappointment']
            },
            'raw_response': 'Mock negative response',
            'token_usage': {'totalTokenCount': 30}
        }
        
        response = self.client.post(reverse('sentiment:analyze'), {
            'text': 'This product is terrible and awful!'
        })
        
        self.assertEqual(response.status_code, 302)
        
        analysis = SentimentAnalysis.objects.first()
        self.assertEqual(analysis.sentiment, 'negative')
        self.assertEqual(analysis.confidence, 0.75)

    @patch('sentiment.views.GeminiSentimentAnalyzer.analyze_sentiment')
    def test_analyze_view_post_neutral_sentiment(self, mock_analyze):
        """Test neutral sentiment analysis"""
        mock_analyze.return_value = {
            'success': True,
            'analysis': {
                'sentiment': 'neutral',
                'confidence': 0.60,
                'explanation': 'Neutral sentiment',
                'key_phrases': ['okay'],
                'emotions': []
            },
            'raw_response': 'Mock neutral response',
            'token_usage': {'totalTokenCount': 20}
        }
        
        response = self.client.post(reverse('sentiment:analyze'), {
            'text': 'This product is okay.'
        })
        
        self.assertEqual(response.status_code, 302)
        
        analysis = SentimentAnalysis.objects.first()
        self.assertEqual(analysis.sentiment, 'neutral')

    def test_analyze_view_post_empty_text(self):
        """Test form validation with empty text"""
        response = self.client.post(reverse('sentiment:analyze'), {
            'text': ''
        })
        
        self.assertEqual(response.status_code, 200)  # Stay on form page
        self.assertContains(response, 'This field is required')

    def test_analyze_view_post_text_too_short(self):
        """Test form validation with text too short"""
        response = self.client.post(reverse('sentiment:analyze'), {
            'text': 'hi'  # Only 2 characters
        })
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'at least 10 characters')

    def test_analyze_view_post_text_too_long(self):
        """Test form validation with text too long"""
        long_text = 'a' * 5001  # Exceeds 5000 character limit
        response = self.client.post(reverse('sentiment:analyze'), {
            'text': long_text
        })
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'cannot exceed 5000 characters')

    def test_analyze_view_post_only_numbers(self):
        """Test form validation with only numbers"""
        response = self.client.post(reverse('sentiment:analyze'), {
            'text': '1234567890'
        })
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'meaningful text')

    def test_analyze_view_post_only_spaces(self):
        """Test form validation with only spaces"""
        response = self.client.post(reverse('sentiment:analyze'), {
            'text': '          '  # Only spaces
        })
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'meaningful characters')

    @patch('sentiment.views.GeminiSentimentAnalyzer.analyze_sentiment')
    def test_analyze_view_api_failure(self, mock_analyze):
        """Test handling of API failure"""
        mock_analyze.return_value = {
            'success': False,
            'error': 'API connection failed'
        }
        
        response = self.client.post(reverse('sentiment:analyze'), {
            'text': 'This should fail'
        })
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Analysis failed')

    @patch('sentiment.views.GeminiSentimentAnalyzer.analyze_sentiment')
    def test_analyze_view_unicode_and_emoji(self, mock_analyze):
        """Test handling of Unicode and emoji content"""
        mock_analyze.return_value = self.mock_success_response
        
        unicode_text = "I love this! 😍❤️ سلام خوبی؟ 你好"
        response = self.client.post(reverse('sentiment:analyze'), {
            'text': unicode_text
        })
        
        self.assertEqual(response.status_code, 302)
        
        analysis = SentimentAnalysis.objects.first()
        self.assertEqual(analysis.text, unicode_text)

    @patch('sentiment.views.GeminiSentimentAnalyzer.analyze_sentiment')
    def test_analyze_view_html_content(self, mock_analyze):
        """Test handling of HTML content"""
        mock_analyze.return_value = self.mock_success_response
        
        html_text = "<script>alert('xss')</script>I love this <b>product</b>!"
        response = self.client.post(reverse('sentiment:analyze'), {
            'text': html_text
        })
        
        self.assertEqual(response.status_code, 302)
        
        analysis = SentimentAnalysis.objects.first()
        self.assertEqual(analysis.text, html_text)

    def test_batch_analyze_view_get(self):
        """Test batch analysis page loads correctly"""
        response = self.client.get(reverse('sentiment:batch_analyze'))
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Batch Sentiment Analysis')
        self.assertIn('form', response.context)

    @patch('sentiment.views.GeminiSentimentAnalyzer.analyze_sentiment')
    def test_batch_analyze_view_post_valid(self, mock_analyze):
        """Test successful batch analysis"""
        mock_analyze.return_value = self.mock_success_response
        
        batch_text = "I love this!\nThis is okay.\nI hate this!"
        response = self.client.post(reverse('sentiment:batch_analyze'), {
            'texts': batch_text
        })
        
        self.assertEqual(response.status_code, 302)  # Redirect to session
        
        # Check that session and analyses were created
        session = AnalysisSession.objects.first()
        self.assertIsNotNone(session)
        self.assertEqual(session.analyses.count(), 3)

    def test_batch_analyze_view_too_many_texts(self):
        """Test batch analysis with too many texts"""
        texts = '\n'.join([f'Text {i}' for i in range(15)])  # 15 texts, max is 10
        response = self.client.post(reverse('sentiment:batch_analyze'), {
            'texts': texts
        })
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Maximum 10 texts')

    def test_batch_analyze_view_empty_texts(self):
        """Test batch analysis with empty input"""
        response = self.client.post(reverse('sentiment:batch_analyze'), {
            'texts': ''
        })
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'at least one text')

    def test_result_view(self):
        """Test analysis result view"""
        analysis = SentimentAnalysis.objects.create(
            text="Test text",
            sentiment="positive",
            confidence=0.85,
            explanation="Test explanation"
        )
        
        response = self.client.get(reverse('sentiment:result', args=[analysis.id]))
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Positive Sentiment')
        self.assertContains(response, 'Test text')
        self.assertContains(response, '85.0%')

    def test_result_view_not_found(self):
        """Test result view with non-existent analysis"""
        response = self.client.get(reverse('sentiment:result', args=[999]))
        
        self.assertEqual(response.status_code, 404)

    def test_analysis_list_view(self):
        """Test analysis list view"""
        # Create some test analyses
        SentimentAnalysis.objects.create(
            text="Positive text",
            sentiment="positive",
            confidence=0.85
        )
        SentimentAnalysis.objects.create(
            text="Negative text",
            sentiment="negative",
            confidence=0.75
        )
        
        response = self.client.get(reverse('sentiment:analysis_list'))
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Analysis History')
        self.assertContains(response, 'Positive text')
        self.assertContains(response, 'Negative text')

    def test_analysis_list_view_filtering(self):
        """Test analysis list view with filtering"""
        SentimentAnalysis.objects.create(
            text="Positive text",
            sentiment="positive",
            confidence=0.85
        )
        SentimentAnalysis.objects.create(
            text="Negative text",
            sentiment="negative",
            confidence=0.75
        )
        
        # Filter by positive sentiment
        response = self.client.get(reverse('sentiment:analysis_list'), {
            'sentiment': 'positive'
        })
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Positive text')
        self.assertNotContains(response, 'Negative text')

    def test_session_detail_view(self):
        """Test session detail view"""
        session = AnalysisSession.objects.create(
            session_id='test-session-123',
            title='Test Session'
        )
        
        SentimentAnalysis.objects.create(
            text="Test text",
            sentiment="positive",
            confidence=0.85,
            session=session
        )
        
        response = self.client.get(reverse('sentiment:session_detail', args=[session.session_id]))
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Session')
        self.assertContains(response, 'Test text')

    def test_api_test_view(self):
        """Test API test page"""
        response = self.client.get(reverse('sentiment:api_test'))
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'API Test Interface')
        self.assertContains(response, 'POST /api/analyze/')

    def test_submit_feedback_view(self):
        """Test feedback submission"""
        analysis = SentimentAnalysis.objects.create(
            text="Test text",
            sentiment="positive",
            confidence=0.85
        )
        
        response = self.client.post(reverse('sentiment:submit_feedback'), {
            'analysis_id': analysis.id,
            'rating': 5,
            'comments': 'Great analysis!'
        })
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertTrue(data['success'])

    def test_submit_feedback_invalid_form(self):
        """Test feedback submission with invalid data"""
        response = self.client.post(reverse('sentiment:submit_feedback'), {
            'analysis_id': 999,  # Non-existent analysis
            'rating': 'invalid'
        })
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertFalse(data['success'])


class APIViewTests(TestCase):
    """Tests for API endpoints"""
    
    def setUp(self):
        self.client = Client()
        self.mock_success_response = {
            'success': True,
            'analysis': {
                'sentiment': 'positive',
                'confidence': 0.85,
                'explanation': 'Test positive sentiment',
                'key_phrases': ['great'],
                'emotions': ['joy']
            },
            'raw_response': 'Mock response',
            'token_usage': {'totalTokenCount': 25}
        }

    @patch('sentiment.views.GeminiSentimentAnalyzer.analyze_sentiment')
    def test_api_analyze_success(self, mock_analyze):
        """Test successful API analysis"""
        mock_analyze.return_value = self.mock_success_response
        
        response = self.client.post(
            reverse('sentiment:api_analyze'),
            json.dumps({'text': 'I love this product!'}),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertTrue(data['success'])
        self.assertEqual(data['data']['sentiment'], 'positive')
        self.assertEqual(data['data']['confidence'], 0.85)

    def test_api_analyze_missing_text(self):
        """Test API with missing text field"""
        response = self.client.post(
            reverse('sentiment:api_analyze'),
            json.dumps({}),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.content)
        self.assertFalse(data['success'])
        self.assertIn('required', data['error'])

    def test_api_analyze_empty_text(self):
        """Test API with empty text"""
        response = self.client.post(
            reverse('sentiment:api_analyze'),
            json.dumps({'text': ''}),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.content)
        self.assertFalse(data['success'])

    def test_api_analyze_text_too_short(self):
        """Test API with text too short"""
        response = self.client.post(
            reverse('sentiment:api_analyze'),
            json.dumps({'text': 'hi'}),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.content)
        self.assertFalse(data['success'])
        self.assertIn('10 characters', data['error'])

    def test_api_analyze_invalid_json(self):
        """Test API with invalid JSON"""
        response = self.client.post(
            reverse('sentiment:api_analyze'),
            'invalid json',
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.content)
        self.assertFalse(data['success'])
        self.assertIn('Invalid JSON', data['error'])

    @patch('sentiment.views.GeminiSentimentAnalyzer.analyze_sentiment')
    def test_api_analyze_service_failure(self, mock_analyze):
        """Test API when service fails"""
        mock_analyze.return_value = {
            'success': False,
            'error': 'Service unavailable'
        }
        
        response = self.client.post(
            reverse('sentiment:api_analyze'),
            json.dumps({'text': 'This should fail'}),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 500)
        data = json.loads(response.content)
        self.assertFalse(data['success'])

    def test_api_analyze_get_method(self):
        """Test API with GET method (should fail)"""
        response = self.client.get(reverse('sentiment:api_analyze'))
        
        self.assertEqual(response.status_code, 405)
        data = json.loads(response.content)
        self.assertFalse(data['success'])
        self.assertIn('not allowed', data['error'])

    @patch('sentiment.views.GeminiSentimentAnalyzer.analyze_sentiment')
    def test_api_analyze_unicode_content(self, mock_analyze):
        """Test API with Unicode and emoji content"""
        mock_analyze.return_value = self.mock_success_response
        
        unicode_text = "I love this! 😍❤️ سلام خوبی؟ 你好"
        response = self.client.post(
            reverse('sentiment:api_analyze'),
            json.dumps({'text': unicode_text}),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertTrue(data['success'])

    @patch('sentiment.views.GeminiSentimentAnalyzer.analyze_sentiment')
    def test_api_analyze_stores_ip_address(self, mock_analyze):
        """Test that API stores client IP address"""
        mock_analyze.return_value = self.mock_success_response
        
        response = self.client.post(
            reverse('sentiment:api_analyze'),
            json.dumps({'text': 'Test text for IP storage'}),
            content_type='application/json',
            HTTP_X_FORWARDED_FOR='192.168.1.100'
        )
        
        self.assertEqual(response.status_code, 200)
        
        analysis = SentimentAnalysis.objects.first()
        self.assertEqual(analysis.ip_address, '192.168.1.100')


class SecurityTests(TestCase):
    """Security-focused tests"""
    
    def setUp(self):
        self.client = Client()

    def test_xss_protection_in_text_display(self):
        """Test XSS protection in text display"""
        xss_text = "<script>alert('XSS')</script>I love this product"
        
        analysis = SentimentAnalysis.objects.create(
            text=xss_text,
            sentiment="positive",
            confidence=0.85
        )
        
        response = self.client.get(reverse('sentiment:result', args=[analysis.id]))
        
        # Check that the malicious script tag is escaped, not that no script tags exist
        self.assertNotContains(response, "<script>alert('XSS')</script>")
        self.assertContains(response, '&lt;script&gt;alert(&#x27;XSS&#x27;)&lt;/script&gt;')

    def test_sql_injection_protection(self):
        """Test SQL injection protection"""
        sql_injection_text = "'; DROP TABLE sentiment_sentimentanalysis; --"
        
        # This should not cause any issues
        response = self.client.post(reverse('sentiment:analyze'), {
            'text': sql_injection_text
        })
        
        # Should still show form validation error (text too short)
        self.assertEqual(response.status_code, 200)
        
        # Verify table still exists by checking we can create records
        analysis = SentimentAnalysis.objects.create(
            text="Test after injection attempt",
            sentiment="neutral",
            confidence=0.5
        )
        self.assertIsNotNone(analysis.id)

    def test_csrf_protection_on_forms(self):
        """Test CSRF protection on form submissions"""
        # Create a client without CSRF token
        csrf_client = Client(enforce_csrf_checks=True)
        
        response = csrf_client.post(reverse('sentiment:analyze'), {
            'text': 'This should fail due to CSRF'
        })
        
        # Should fail with CSRF error
        self.assertEqual(response.status_code, 403)

    def test_api_csrf_exemption(self):
        """Test that API endpoint is exempt from CSRF"""
        csrf_client = Client(enforce_csrf_checks=True)
        
        # API should work without CSRF token
        response = csrf_client.post(
            reverse('sentiment:api_analyze'),
            json.dumps({'text': 'This should work without CSRF'}),
            content_type='application/json'
        )
        
        # Should not fail with CSRF error (but may fail for other reasons like missing mock)
        self.assertNotEqual(response.status_code, 403) 