from django.test import TestCase
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.utils import timezone
from datetime import timedelta

from sentiment.models import SentimentAnalysis, AnalysisSession


class SentimentAnalysisModelTests(TestCase):
    """Tests for SentimentAnalysis model"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        
        self.session = AnalysisSession.objects.create(
            session_id='test-session-123',
            title='Test Session',
            user=self.user
        )

    def test_create_sentiment_analysis(self):
        """Test creating a basic sentiment analysis"""
        analysis = SentimentAnalysis.objects.create(
            text="I love this product!",
            sentiment="positive",
            confidence=0.85,
            explanation="Positive sentiment detected",
            user=self.user
        )
        
        self.assertEqual(analysis.text, "I love this product!")
        self.assertEqual(analysis.sentiment, "positive")
        self.assertEqual(analysis.confidence, 0.85)
        self.assertEqual(analysis.user, self.user)
        self.assertIsNotNone(analysis.created_at)

    def test_sentiment_choices_validation(self):
        """Test that sentiment field validates choices"""
        analysis = SentimentAnalysis(
            text="Test text",
            sentiment="invalid_sentiment",  # Invalid choice
            confidence=0.5
        )
        
        with self.assertRaises(ValidationError):
            analysis.full_clean()

    def test_confidence_range_validation(self):
        """Test confidence value range"""
        # Test valid confidence values
        for confidence in [0.0, 0.5, 1.0]:
            analysis = SentimentAnalysis.objects.create(
                text=f"Test text {confidence}",
                sentiment="neutral",
                confidence=confidence
            )
            self.assertEqual(analysis.confidence, confidence)

    def test_json_fields(self):
        """Test JSON fields for key phrases and emotions"""
        key_phrases = ["great", "amazing", "wonderful"]
        emotions = ["joy", "happiness", "excitement"]
        
        analysis = SentimentAnalysis.objects.create(
            text="This is great and amazing!",
            sentiment="positive",
            confidence=0.9,
            key_phrases=key_phrases,
            emotions=emotions
        )
        
        # Refresh from database
        analysis.refresh_from_db()
        
        self.assertEqual(analysis.key_phrases, key_phrases)
        self.assertEqual(analysis.emotions, emotions)

    def test_empty_json_fields(self):
        """Test JSON fields with empty lists"""
        analysis = SentimentAnalysis.objects.create(
            text="Neutral text",
            sentiment="neutral",
            confidence=0.5,
            key_phrases=[],
            emotions=[]
        )
        
        analysis.refresh_from_db()
        self.assertEqual(analysis.key_phrases, [])
        self.assertEqual(analysis.emotions, [])

    def test_default_values(self):
        """Test model default values"""
        analysis = SentimentAnalysis.objects.create(
            text="Test text"
        )
        
        self.assertEqual(analysis.sentiment, "unknown")
        self.assertEqual(analysis.confidence, 0.0)
        self.assertEqual(analysis.key_phrases, [])
        self.assertEqual(analysis.emotions, [])
        self.assertIsNotNone(analysis.created_at)

    def test_string_representation(self):
        """Test model __str__ method"""
        analysis = SentimentAnalysis.objects.create(
            text="This is a long text that should be truncated in the string representation",
            sentiment="positive",
            confidence=0.85
        )
        
        str_repr = str(analysis)
        self.assertIn("Positive", str_repr)
        self.assertIn("0.85", str_repr)
        self.assertTrue(len(str_repr) < 100)  # Should be truncated

    def test_confidence_percentage_property(self):
        """Test confidence_percentage property"""
        analysis = SentimentAnalysis.objects.create(
            text="Test text",
            sentiment="positive",
            confidence=0.8567
        )
        
        self.assertEqual(analysis.confidence_percentage, 85.7)

    def test_text_preview_property(self):
        """Test text_preview property"""
        short_text = "Short text"
        analysis1 = SentimentAnalysis.objects.create(
            text=short_text,
            sentiment="neutral"
        )
        self.assertEqual(analysis1.text_preview, short_text)
        
        long_text = "A" * 150  # Longer than 100 characters
        analysis2 = SentimentAnalysis.objects.create(
            text=long_text,
            sentiment="neutral"
        )
        self.assertEqual(len(analysis2.text_preview), 103)  # 100 + "..."
        self.assertTrue(analysis2.text_preview.endswith("..."))

    def test_get_sentiment_color(self):
        """Test get_sentiment_color method"""
        test_cases = [
            ("positive", "success"),
            ("negative", "danger"),
            ("neutral", "secondary"),
            ("unknown", "warning")
        ]
        
        for sentiment, expected_color in test_cases:
            analysis = SentimentAnalysis.objects.create(
                text="Test",
                sentiment=sentiment
            )
            self.assertEqual(analysis.get_sentiment_color(), expected_color)

    def test_get_confidence_level(self):
        """Test get_confidence_level method"""
        test_cases = [
            (0.9, "High"),
            (0.7, "Medium"),
            (0.5, "Low"),
            (0.3, "Very Low")
        ]
        
        for confidence, expected_level in test_cases:
            analysis = SentimentAnalysis.objects.create(
                text="Test",
                confidence=confidence
            )
            self.assertEqual(analysis.get_confidence_level(), expected_level)

    def test_unicode_text_handling(self):
        """Test handling of Unicode and emoji text"""
        unicode_text = "I love this! 😍❤️ سلام خوبی؟ 你好"
        
        analysis = SentimentAnalysis.objects.create(
            text=unicode_text,
            sentiment="positive",
            confidence=0.8
        )
        
        analysis.refresh_from_db()
        self.assertEqual(analysis.text, unicode_text)

    def test_very_long_text_storage(self):
        """Test storing very long text"""
        very_long_text = "This is a test sentence. " * 1000  # Very long text
        
        analysis = SentimentAnalysis.objects.create(
            text=very_long_text,
            sentiment="neutral",
            confidence=0.5
        )
        
        analysis.refresh_from_db()
        self.assertEqual(analysis.text, very_long_text)

    def test_html_content_storage(self):
        """Test storing HTML content safely"""
        html_text = "<script>alert('xss')</script>I love this <b>product</b>!"
        
        analysis = SentimentAnalysis.objects.create(
            text=html_text,
            sentiment="positive",
            confidence=0.8
        )
        
        analysis.refresh_from_db()
        self.assertEqual(analysis.text, html_text)  # Stored as-is

    def test_metadata_fields(self):
        """Test metadata fields are stored correctly"""
        token_usage = {
            "promptTokenCount": 10,
            "candidatesTokenCount": 15,
            "totalTokenCount": 25
        }
        
        analysis = SentimentAnalysis.objects.create(
            text="Test text",
            sentiment="positive",
            confidence=0.8,
            ip_address="192.168.1.1",
            raw_response="Mock API response",
            token_usage=token_usage,
            processing_time=1.234,
            session=self.session
        )
        
        analysis.refresh_from_db()
        self.assertEqual(analysis.ip_address, "192.168.1.1")
        self.assertEqual(analysis.raw_response, "Mock API response")
        self.assertEqual(analysis.token_usage, token_usage)
        self.assertEqual(analysis.processing_time, 1.234)
        self.assertEqual(analysis.session, self.session)

    def test_ordering(self):
        """Test default ordering by created_at desc"""
        # Create analyses with different timestamps
        analysis1 = SentimentAnalysis.objects.create(
            text="First analysis",
            sentiment="positive"
        )
        
        # Simulate later timestamp
        later_time = timezone.now() + timedelta(minutes=1)
        analysis2 = SentimentAnalysis.objects.create(
            text="Second analysis",
            sentiment="negative"
        )
        analysis2.created_at = later_time
        analysis2.save()
        
        analyses = list(SentimentAnalysis.objects.all())
        self.assertEqual(analyses[0], analysis2)  # Most recent first
        self.assertEqual(analyses[1], analysis1)


class AnalysisSessionModelTests(TestCase):
    """Tests for AnalysisSession model"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )

    def test_create_analysis_session(self):
        """Test creating an analysis session"""
        session = AnalysisSession.objects.create(
            session_id='test-session-123',
            title='Test Session',
            description='A test session',
            user=self.user
        )
        
        self.assertEqual(session.session_id, 'test-session-123')
        self.assertEqual(session.title, 'Test Session')
        self.assertEqual(session.description, 'A test session')
        self.assertEqual(session.user, self.user)
        self.assertIsNotNone(session.created_at)

    def test_unique_session_id(self):
        """Test session_id uniqueness constraint"""
        AnalysisSession.objects.create(
            session_id='unique-session-123',
            title='First Session'
        )
        
        with self.assertRaises(IntegrityError):
            AnalysisSession.objects.create(
                session_id='unique-session-123',  # Duplicate
                title='Second Session'
            )

    def test_string_representation(self):
        """Test session __str__ method"""
        session = AnalysisSession.objects.create(
            session_id='test-123',
            title='My Test Session'
        )
        
        str_repr = str(session)
        self.assertIn('test-123', str_repr)
        self.assertIn('My Test Session', str_repr)

    def test_string_representation_without_title(self):
        """Test session __str__ method without title"""
        session = AnalysisSession.objects.create(
            session_id='test-456'
        )
        
        str_repr = str(session)
        self.assertIn('test-456', str_repr)
        self.assertIn('Untitled', str_repr)

    def test_analysis_count_property(self):
        """Test analysis_count property"""
        session = AnalysisSession.objects.create(
            session_id='count-test-123',
            title='Count Test Session'
        )
        
        # Initially no analyses
        self.assertEqual(session.analysis_count, 0)
        
        # Add some analyses
        for i in range(3):
            SentimentAnalysis.objects.create(
                text=f"Test text {i}",
                sentiment="positive",
                session=session
            )
        
        # Refresh and check count
        session.refresh_from_db()
        self.assertEqual(session.analysis_count, 3)

    def test_get_sentiment_summary(self):
        """Test get_sentiment_summary method"""
        session = AnalysisSession.objects.create(
            session_id='summary-test-123',
            title='Summary Test Session'
        )
        
        # Create analyses with different sentiments
        sentiments = ['positive', 'positive', 'negative', 'neutral']
        for sentiment in sentiments:
            SentimentAnalysis.objects.create(
                text=f"Test {sentiment} text",
                sentiment=sentiment,
                session=session
            )
        
        summary = session.get_sentiment_summary()
        expected_summary = {
            'positive': 2,
            'negative': 1,
            'neutral': 1
        }
        
        self.assertEqual(summary, expected_summary)

    def test_get_sentiment_summary_empty_session(self):
        """Test get_sentiment_summary with no analyses"""
        session = AnalysisSession.objects.create(
            session_id='empty-session-123',
            title='Empty Session'
        )
        
        summary = session.get_sentiment_summary()
        self.assertEqual(summary, {})

    def test_session_analyses_relationship(self):
        """Test relationship between session and analyses"""
        session = AnalysisSession.objects.create(
            session_id='relationship-test-123',
            title='Relationship Test'
        )
        
        analysis = SentimentAnalysis.objects.create(
            text="Test text",
            sentiment="positive",
            session=session
        )
        
        # Test forward relationship
        self.assertEqual(analysis.session, session)
        
        # Test reverse relationship
        self.assertIn(analysis, session.analyses.all())
        self.assertEqual(session.analyses.count(), 1)

    def test_session_cascade_delete(self):
        """Test that deleting session cascades to analyses"""
        session = AnalysisSession.objects.create(
            session_id='cascade-test-123',
            title='Cascade Test'
        )
        
        analysis = SentimentAnalysis.objects.create(
            text="Test text",
            sentiment="positive",
            session=session
        )
        
        analysis_id = analysis.id
        
        # Delete session
        session.delete()
        
        # Analysis should also be deleted
        with self.assertRaises(SentimentAnalysis.DoesNotExist):
            SentimentAnalysis.objects.get(id=analysis_id)

    def test_optional_fields(self):
        """Test that title, description, and user are optional"""
        session = AnalysisSession.objects.create(
            session_id='minimal-session-123'
        )
        
        self.assertEqual(session.title, '')
        self.assertEqual(session.description, '')
        self.assertIsNone(session.user)

    def test_default_ordering(self):
        """Test sessions are ordered by created_at desc"""
        session1 = AnalysisSession.objects.create(
            session_id='session-1',
            title='First Session'
        )
        
        # Simulate later timestamp
        later_time = timezone.now() + timedelta(minutes=1)
        session2 = AnalysisSession.objects.create(
            session_id='session-2',
            title='Second Session'
        )
        session2.created_at = later_time
        session2.save()
        
        sessions = list(AnalysisSession.objects.all())
        self.assertEqual(sessions[0], session2)  # Most recent first
        self.assertEqual(sessions[1], session1)


class ModelIntegrationTests(TestCase):
    """Integration tests between models"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )

    def test_user_analyses_relationship(self):
        """Test relationship between user and analyses"""
        analysis1 = SentimentAnalysis.objects.create(
            text="User's first analysis",
            sentiment="positive",
            user=self.user
        )
        
        analysis2 = SentimentAnalysis.objects.create(
            text="User's second analysis",
            sentiment="negative",
            user=self.user
        )
        
        # Test reverse relationship
        user_analyses = SentimentAnalysis.objects.filter(user=self.user)
        self.assertEqual(user_analyses.count(), 2)
        self.assertIn(analysis1, user_analyses)
        self.assertIn(analysis2, user_analyses)

    def test_user_sessions_relationship(self):
        """Test relationship between user and sessions"""
        session1 = AnalysisSession.objects.create(
            session_id='user-session-1',
            title='User Session 1',
            user=self.user
        )
        
        session2 = AnalysisSession.objects.create(
            session_id='user-session-2',
            title='User Session 2',
            user=self.user
        )
        
        user_sessions = AnalysisSession.objects.filter(user=self.user)
        self.assertEqual(user_sessions.count(), 2)
        self.assertIn(session1, user_sessions)
        self.assertIn(session2, user_sessions)

    def test_complex_session_with_multiple_analyses(self):
        """Test a complex scenario with session containing multiple analyses"""
        session = AnalysisSession.objects.create(
            session_id='complex-session-123',
            title='Complex Test Session',
            description='A session with multiple analyses',
            user=self.user
        )
        
        # Create analyses with different sentiments and metadata
        analyses_data = [
            {
                'text': 'I love this product!',
                'sentiment': 'positive',
                'confidence': 0.85,
                'key_phrases': ['love', 'product'],
                'emotions': ['joy']
            },
            {
                'text': 'This is terrible!',
                'sentiment': 'negative',
                'confidence': 0.75,
                'key_phrases': ['terrible'],
                'emotions': ['anger']
            },
            {
                'text': 'It is okay.',
                'sentiment': 'neutral',
                'confidence': 0.60,
                'key_phrases': ['okay'],
                'emotions': []
            }
        ]
        
        for data in analyses_data:
            SentimentAnalysis.objects.create(
                session=session,
                user=self.user,
                **data
            )
        
        # Test session summary
        summary = session.get_sentiment_summary()
        expected_summary = {
            'positive': 1,
            'negative': 1,
            'neutral': 1
        }
        self.assertEqual(summary, expected_summary)
        
        # Test session analysis count
        self.assertEqual(session.analysis_count, 3)
        
        # Test all analyses belong to session
        session_analyses = session.analyses.all()
        self.assertEqual(session_analyses.count(), 3)
        
        # Test all analyses belong to user
        user_analyses = SentimentAnalysis.objects.filter(user=self.user)
        self.assertEqual(user_analyses.count(), 3) 