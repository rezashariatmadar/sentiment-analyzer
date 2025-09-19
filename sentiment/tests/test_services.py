import json
from unittest.mock import patch, Mock
from django.test import TestCase
from django.conf import settings
import requests

from sentiment.services import GeminiSentimentAnalyzer


class GeminiSentimentAnalyzerTests(TestCase):
    """Unit tests for Gemini API integration service"""
    
    def setUp(self):
        self.analyzer = GeminiSentimentAnalyzer()
        self.valid_response = {
            'candidates': [{
                'content': {
                    'parts': [{
                        'text': '{"sentiment": "positive", "confidence": 0.85, "explanation": "Test explanation", "key_phrases": ["great"], "emotions": ["joy"]}'
                    }],
                    'role': 'model'
                },
                'finishReason': 'STOP'
            }],
            'usageMetadata': {
                'promptTokenCount': 10,
                'candidatesTokenCount': 15,
                'totalTokenCount': 25
            }
        }

    def test_analyzer_initialization(self):
        """Test analyzer initializes with correct API key"""
        self.assertEqual(self.analyzer.api_key, settings.GEMINI_API_KEY)
        self.assertIsNotNone(self.analyzer.base_url)

    def test_missing_api_key(self):
        """Test analyzer handles missing API key"""
        with patch.object(settings, 'GEMINI_API_KEY', None):
            analyzer = GeminiSentimentAnalyzer()
            with self.assertRaises(ValueError):
                analyzer.analyze_sentiment("test text")

    @patch('sentiment.services.requests.post')
    def test_successful_positive_sentiment(self, mock_post):
        """Test successful positive sentiment analysis"""
        mock_response = Mock()
        mock_response.json.return_value = self.valid_response
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response

        result = self.analyzer.analyze_sentiment("I love this product!")
        
        self.assertTrue(result['success'])
        self.assertEqual(result['analysis']['sentiment'], 'positive')
        self.assertEqual(result['analysis']['confidence'], 0.85)
        self.assertIn('great', result['analysis']['key_phrases'])
        self.assertIn('joy', result['analysis']['emotions'])

    @patch('sentiment.services.requests.post')
    def test_negative_sentiment(self, mock_post):
        """Test negative sentiment analysis"""
        negative_response = self.valid_response.copy()
        negative_response['candidates'][0]['content']['parts'][0]['text'] = \
            '{"sentiment": "negative", "confidence": 0.75, "explanation": "Negative sentiment", "key_phrases": ["terrible"], "emotions": ["anger"]}'
        
        mock_response = Mock()
        mock_response.json.return_value = negative_response
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response

        result = self.analyzer.analyze_sentiment("This is terrible!")
        
        self.assertTrue(result['success'])
        self.assertEqual(result['analysis']['sentiment'], 'negative')
        self.assertEqual(result['analysis']['confidence'], 0.75)

    @patch('sentiment.services.requests.post')
    def test_neutral_sentiment(self, mock_post):
        """Test neutral sentiment analysis"""
        neutral_response = self.valid_response.copy()
        neutral_response['candidates'][0]['content']['parts'][0]['text'] = \
            '{"sentiment": "neutral", "confidence": 0.60, "explanation": "Neutral sentiment", "key_phrases": ["okay"], "emotions": []}'
        
        mock_response = Mock()
        mock_response.json.return_value = neutral_response
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response

        result = self.analyzer.analyze_sentiment("It's okay.")
        
        self.assertTrue(result['success'])
        self.assertEqual(result['analysis']['sentiment'], 'neutral')
        self.assertEqual(result['analysis']['confidence'], 0.60)

    @patch('sentiment.services.requests.post')
    def test_api_timeout_error(self, mock_post):
        """Test API timeout handling"""
        mock_post.side_effect = requests.exceptions.Timeout("Request timeout")
        
        result = self.analyzer.analyze_sentiment("test text")
        
        self.assertFalse(result['success'])
        self.assertIn('timeout', result['error'].lower())

    @patch('sentiment.services.requests.post')
    def test_api_connection_error(self, mock_post):
        """Test API connection error handling"""
        mock_post.side_effect = requests.exceptions.ConnectionError("Connection failed")
        
        result = self.analyzer.analyze_sentiment("test text")
        
        self.assertFalse(result['success'])
        self.assertIn('failed', result['error'].lower())

    @patch('sentiment.services.requests.post')
    def test_api_500_error(self, mock_post):
        """Test API 500 error handling"""
        mock_response = Mock()
        mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError("500 Server Error")
        mock_post.return_value = mock_response
        
        result = self.analyzer.analyze_sentiment("test text")
        
        self.assertFalse(result['success'])
        self.assertIn('500', result['error'])

    @patch('sentiment.services.requests.post')
    def test_malformed_json_response(self, mock_post):
        """Test handling of malformed JSON response"""
        malformed_response = self.valid_response.copy()
        malformed_response['candidates'][0]['content']['parts'][0]['text'] = 'Invalid JSON {'
        
        mock_response = Mock()
        mock_response.json.return_value = malformed_response
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response

        result = self.analyzer.analyze_sentiment("test text")
        
        # Should fall back to fallback parser
        self.assertTrue(result['success'])
        self.assertIn(result['analysis']['sentiment'], ['positive', 'negative', 'neutral'])

    @patch('sentiment.services.requests.post')
    def test_empty_api_response(self, mock_post):
        """Test handling of empty API response"""
        empty_response = {'candidates': []}
        
        mock_response = Mock()
        mock_response.json.return_value = empty_response
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response

        result = self.analyzer.analyze_sentiment("test text")
        
        self.assertFalse(result['success'])
        self.assertIn('No response', result['error'])

    @patch('sentiment.services.requests.post')
    def test_rate_limit_error(self, mock_post):
        """Test rate limit (429) error handling"""
        mock_response = Mock()
        mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError("429 Too Many Requests")
        mock_post.return_value = mock_response
        
        result = self.analyzer.analyze_sentiment("test text")
        
        self.assertFalse(result['success'])
        self.assertIn('429', result['error'])

    def test_fallback_parser_positive(self):
        """Test fallback parser with positive keywords"""
        result = self.analyzer._parse_fallback_response("This is great and excellent!")
        
        self.assertTrue(result['success'])
        self.assertEqual(result['analysis']['sentiment'], 'positive')
        self.assertGreater(result['analysis']['confidence'], 0.5)

    def test_fallback_parser_negative(self):
        """Test fallback parser with negative keywords"""
        result = self.analyzer._parse_fallback_response("This is terrible and bad!")
        
        self.assertTrue(result['success'])
        self.assertEqual(result['analysis']['sentiment'], 'negative')
        self.assertGreater(result['analysis']['confidence'], 0.5)

    def test_fallback_parser_neutral(self):
        """Test fallback parser with neutral content"""
        result = self.analyzer._parse_fallback_response("This is a normal sentence.")
        
        self.assertTrue(result['success'])
        self.assertEqual(result['analysis']['sentiment'], 'neutral')
        self.assertEqual(result['analysis']['confidence'], 0.5)

    @patch('sentiment.services.requests.post')
    def test_batch_analyze(self, mock_post):
        """Test batch analysis functionality"""
        mock_response = Mock()
        mock_response.json.return_value = self.valid_response
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response

        texts = ["I love this!", "This is okay.", "I hate this!"]
        results = self.analyzer.batch_analyze(texts)
        
        self.assertEqual(len(results), 3)
        for result in results:
            self.assertTrue(result['success'])
            self.assertIn('sentiment', result['analysis'])

    @patch('sentiment.services.requests.post')
    def test_unicode_and_emoji_handling(self, mock_post):
        """Test handling of Unicode and emoji content"""
        mock_response = Mock()
        mock_response.json.return_value = self.valid_response
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response

        unicode_text = "I love this! 😍❤️ سلام خوبی؟ 你好"
        result = self.analyzer.analyze_sentiment(unicode_text)
        
        self.assertTrue(result['success'])
        # Verify the request was made with proper encoding
        mock_post.assert_called_once()
        call_kwargs = mock_post.call_args[1]
        self.assertIn('json', call_kwargs)

    @patch('sentiment.services.requests.post')
    def test_very_long_text(self, mock_post):
        """Test handling of very long text input"""
        mock_response = Mock()
        mock_response.json.return_value = self.valid_response
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response

        long_text = "This is a test. " * 1000  # Very long text
        result = self.analyzer.analyze_sentiment(long_text)
        
        self.assertTrue(result['success'])
        mock_post.assert_called_once()

    @patch('sentiment.services.requests.post')
    def test_html_content_handling(self, mock_post):
        """Test handling of HTML content in text"""
        mock_response = Mock()
        mock_response.json.return_value = self.valid_response
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response

        html_text = "<script>alert('xss')</script>I love this <b>product</b>!"
        result = self.analyzer.analyze_sentiment(html_text)
        
        self.assertTrue(result['success'])
        # Verify HTML content was sent to API (API should handle sanitization)
        mock_post.assert_called_once()

    @patch('sentiment.services.requests.post')
    def test_missing_required_fields_in_response(self, mock_post):
        """Test handling when API response is missing required fields"""
        incomplete_response = self.valid_response.copy()
        incomplete_response['candidates'][0]['content']['parts'][0]['text'] = \
            '{"sentiment": "positive"}'  # Missing confidence and other fields
        
        mock_response = Mock()
        mock_response.json.return_value = incomplete_response
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response

        result = self.analyzer.analyze_sentiment("test text")
        
        self.assertTrue(result['success'])
        self.assertEqual(result['analysis']['sentiment'], 'positive')
        self.assertEqual(result['analysis']['confidence'], 0.5)  # Default value
        self.assertEqual(result['analysis']['explanation'], 'unknown')  # Default value 