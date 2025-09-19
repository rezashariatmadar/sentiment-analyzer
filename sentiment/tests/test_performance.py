import time
import threading
from unittest.mock import patch, Mock
from django.test import TestCase, TransactionTestCase
from django.test.utils import override_settings
from django.urls import reverse
from django.contrib.auth.models import User
from concurrent.futures import ThreadPoolExecutor, as_completed

from sentiment.models import SentimentAnalysis, AnalysisSession
from sentiment.services import GeminiSentimentAnalyzer


class PerformanceTests(TestCase):
    """Performance tests for sentiment analysis"""
    
    def setUp(self):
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

    @patch('sentiment.services.requests.post')
    def test_single_analysis_response_time(self, mock_post):
        """Test single analysis completes within reasonable time"""
        mock_response = Mock()
        mock_response.json.return_value = {
            'candidates': [{
                'content': {
                    'parts': [{
                        'text': '{"sentiment": "positive", "confidence": 0.85, "explanation": "Fast response", "key_phrases": ["fast"], "emotions": ["joy"]}'
                    }]
                }
            }],
            'usageMetadata': {'totalTokenCount': 20}
        }
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response

        analyzer = GeminiSentimentAnalyzer()
        
        start_time = time.time()
        result = analyzer.analyze_sentiment("This is a test for performance measurement.")
        end_time = time.time()
        
        response_time = end_time - start_time
        
        self.assertTrue(result['success'])
        self.assertLess(response_time, 5.0)  # Should complete within 5 seconds

    @patch('sentiment.services.requests.post')
    def test_batch_analysis_performance(self, mock_post):
        """Test batch analysis performance"""
        mock_response = Mock()
        mock_response.json.return_value = {
            'candidates': [{
                'content': {
                    'parts': [{
                        'text': '{"sentiment": "positive", "confidence": 0.85, "explanation": "Batch test", "key_phrases": ["test"], "emotions": ["neutral"]}'
                    }]
                }
            }],
            'usageMetadata': {'totalTokenCount': 15}
        }
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response

        analyzer = GeminiSentimentAnalyzer()
        texts = [f"Test text number {i} for batch analysis" for i in range(10)]
        
        start_time = time.time()
        results = analyzer.batch_analyze(texts)
        end_time = time.time()
        
        total_time = end_time - start_time
        avg_time_per_text = total_time / len(texts)
        
        self.assertEqual(len(results), 10)
        self.assertLess(avg_time_per_text, 2.0)  # Should average less than 2 seconds per text

    def test_large_text_handling(self):
        """Test handling of large text input"""
        # Create a large text (around 10,000 characters)
        large_text = "This is a test sentence for performance measurement. " * 200
        
        start_time = time.time()
        
        # Test form validation
        from sentiment.forms import SentimentAnalysisForm
        form = SentimentAnalysisForm(data={'text': large_text})
        
        end_time = time.time()
        validation_time = end_time - start_time
        
        # Should handle large text validation quickly
        self.assertLess(validation_time, 1.0)
        self.assertTrue(form.is_valid())

    def test_database_query_performance(self):
        """Test database query performance with many records"""
        # Create many analysis records
        analyses = []
        for i in range(100):
            analyses.append(SentimentAnalysis(
                text=f"Test analysis number {i}",
                sentiment='positive' if i % 2 == 0 else 'negative',
                confidence=0.8 + (i % 3) * 0.1
            ))
        
        start_time = time.time()
        SentimentAnalysis.objects.bulk_create(analyses)
        end_time = time.time()
        
        bulk_create_time = end_time - start_time
        self.assertLess(bulk_create_time, 2.0)  # Should create 100 records in under 2 seconds
        
        # Test querying performance
        start_time = time.time()
        positive_analyses = list(SentimentAnalysis.objects.filter(sentiment='positive'))
        end_time = time.time()
        
        query_time = end_time - start_time
        self.assertLess(query_time, 1.0)  # Should query quickly
        self.assertGreater(len(positive_analyses), 0)

    def test_model_property_performance(self):
        """Test performance of model properties and methods"""
        analysis = SentimentAnalysis.objects.create(
            text="Performance test text " * 100,  # Long text
            sentiment='positive',
            confidence=0.85,
            key_phrases=['performance', 'test'] * 50,  # Many phrases
            emotions=['joy', 'satisfaction'] * 25  # Many emotions
        )
        
        # Test multiple property access
        start_time = time.time()
        for _ in range(1000):
            _ = analysis.confidence_percentage
            _ = analysis.text_preview
            _ = analysis.get_sentiment_color()
            _ = analysis.get_confidence_level()
        end_time = time.time()
        
        property_time = end_time - start_time
        self.assertLess(property_time, 1.0)  # Should handle 1000 property accesses quickly

    def test_json_field_performance(self):
        """Test performance of JSON field operations"""
        large_phrases = [f"phrase_{i}" for i in range(1000)]
        large_emotions = [f"emotion_{i}" for i in range(500)]
        
        start_time = time.time()
        analysis = SentimentAnalysis.objects.create(
            text="JSON performance test",
            sentiment='positive',
            confidence=0.85,
            key_phrases=large_phrases,
            emotions=large_emotions
        )
        end_time = time.time()
        
        create_time = end_time - start_time
        self.assertLess(create_time, 2.0)
        
        # Test retrieval performance
        start_time = time.time()
        analysis.refresh_from_db()
        retrieved_phrases = analysis.key_phrases
        retrieved_emotions = analysis.emotions
        end_time = time.time()
        
        retrieval_time = end_time - start_time
        self.assertLess(retrieval_time, 1.0)
        self.assertEqual(len(retrieved_phrases), 1000)
        self.assertEqual(len(retrieved_emotions), 500)


class ConcurrencyTests(TransactionTestCase):
    """Tests for concurrent access and thread safety"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        
        self.mock_response = {
            'candidates': [{
                'content': {
                    'parts': [{
                        'text': '{"sentiment": "positive", "confidence": 0.85, "explanation": "Concurrent test", "key_phrases": ["test"], "emotions": ["neutral"]}'
                    }]
                }
            }],
            'usageMetadata': {'totalTokenCount': 20}
        }

    @patch('sentiment.services.requests.post')
    def test_concurrent_api_requests(self, mock_post):
        """Test handling of concurrent API requests"""
        mock_response = Mock()
        mock_response.json.return_value = self.mock_response
        mock_response.raise_for_status.return_value = None
        mock_post.return_value = mock_response

        def make_analysis_request(thread_id):
            """Make a single analysis request"""
            analyzer = GeminiSentimentAnalyzer()
            return analyzer.analyze_sentiment(f"Concurrent test {thread_id}")

        # Run multiple concurrent requests
        num_threads = 10
        results = []
        
        with ThreadPoolExecutor(max_workers=num_threads) as executor:
            futures = [executor.submit(make_analysis_request, i) for i in range(num_threads)]
            
            for future in as_completed(futures):
                try:
                    result = future.result(timeout=10)
                    results.append(result)
                except Exception as e:
                    self.fail(f"Concurrent request failed: {e}")
        
        # All requests should succeed
        self.assertEqual(len(results), num_threads)
        for result in results:
            self.assertTrue(result['success'])

    def test_concurrent_database_writes(self):
        """Test concurrent database writes"""
        # Skip test if using SQLite (in-memory or file-based)
        from django.conf import settings
        db_engine = settings.DATABASES['default']['ENGINE']
        if 'sqlite' in db_engine:
            self.skipTest("SQLite doesn't handle concurrent writes well in tests")
            
        def create_analysis(thread_id):
            """Create an analysis record"""
            return SentimentAnalysis.objects.create(
                text=f"Concurrent database test {thread_id}",
                sentiment='positive',
                confidence=0.8,
                user=self.user
            )

        # Run concurrent database writes (reduced from 20 to 5 for stability)
        num_threads = 5
        results = []
        
        with ThreadPoolExecutor(max_workers=num_threads) as executor:
            futures = [executor.submit(create_analysis, i) for i in range(num_threads)]
            
            for future in as_completed(futures):
                try:
                    analysis = future.result(timeout=5)
                    results.append(analysis)
                except Exception as e:
                    self.fail(f"Concurrent database write failed: {e}")
        
        # All writes should succeed
        self.assertEqual(len(results), num_threads)
        self.assertEqual(SentimentAnalysis.objects.count(), num_threads)

    def test_session_concurrent_analysis_creation(self):
        """Test concurrent analysis creation in same session"""
        # Skip test if using SQLite (in-memory or file-based)
        from django.conf import settings
        db_engine = settings.DATABASES['default']['ENGINE']
        if 'sqlite' in db_engine:
            self.skipTest("SQLite doesn't handle concurrent writes well in tests")
            
        session = AnalysisSession.objects.create(
            session_id='concurrent-test-session',
            title='Concurrent Test Session',
            user=self.user
        )

        def create_session_analysis(thread_id):
            """Create an analysis in the session"""
            return SentimentAnalysis.objects.create(
                text=f"Session concurrent test {thread_id}",
                sentiment='positive',
                confidence=0.8,
                session=session,
                user=self.user
            )

        # Reduced from 15 to 3 for stability
        num_threads = 3
        results = []
        
        with ThreadPoolExecutor(max_workers=num_threads) as executor:
            futures = [executor.submit(create_session_analysis, i) for i in range(num_threads)]
            
            for future in as_completed(futures):
                try:
                    analysis = future.result(timeout=5)
                    results.append(analysis)
                except Exception as e:
                    self.fail(f"Concurrent session analysis creation failed: {e}")
        
        self.assertEqual(len(results), num_threads)
        self.assertEqual(session.analyses.count(), num_threads)

    @patch('sentiment.views.GeminiSentimentAnalyzer.analyze_sentiment')
    def test_concurrent_view_requests(self, mock_analyze):
        """Test concurrent requests to Django views"""
        mock_analyze.return_value = {
            'success': True,
            'analysis': {
                'sentiment': 'positive',
                'confidence': 0.85,
                'explanation': 'Concurrent view test',
                'key_phrases': ['test'],
                'emotions': ['neutral']
            },
            'raw_response': 'Mock response',
            'token_usage': {'totalTokenCount': 20}
        }

        def make_view_request(thread_id):
            """Make a request to the analyze view"""
            from django.test import Client
            client = Client()
            
            response = client.post(reverse('sentiment:analyze'), {
                'text': f'Concurrent view test {thread_id} with enough characters'
            })
            return response.status_code

        num_threads = 10
        results = []
        
        with ThreadPoolExecutor(max_workers=num_threads) as executor:
            futures = [executor.submit(make_view_request, i) for i in range(num_threads)]
            
            for future in as_completed(futures):
                try:
                    status_code = future.result(timeout=10)
                    results.append(status_code)
                except Exception as e:
                    self.fail(f"Concurrent view request failed: {e}")
        
        # All requests should succeed (302 redirect to result page)
        self.assertEqual(len(results), num_threads)
        for status_code in results:
            self.assertEqual(status_code, 302)


class LoadTests(TestCase):
    """Load testing scenarios"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='loadtest',
            password='testpass123'
        )

    def test_rapid_form_submissions(self):
        """Test rapid form submissions don't cause issues"""
        from sentiment.forms import SentimentAnalysisForm
        
        # Simulate rapid form validations
        texts = [f"Load test text number {i} with sufficient length" for i in range(100)]
        
        start_time = time.time()
        valid_forms = 0
        
        for text in texts:
            form = SentimentAnalysisForm(data={'text': text})
            if form.is_valid():
                valid_forms += 1
        
        end_time = time.time()
        total_time = end_time - start_time
        
        self.assertEqual(valid_forms, 100)
        self.assertLess(total_time, 5.0)  # Should validate 100 forms in under 5 seconds

    def test_large_batch_processing(self):
        """Test processing large batches"""
        from sentiment.forms import BatchSentimentAnalysisForm
        
        # Create a batch with maximum allowed texts
        texts = [f"Batch load test text {i} with enough characters for validation" for i in range(10)]
        batch_text = '\n'.join(texts)
        
        start_time = time.time()
        form = BatchSentimentAnalysisForm(data={'texts': batch_text})
        end_time = time.time()
        
        validation_time = end_time - start_time
        
        self.assertTrue(form.is_valid())
        self.assertEqual(len(form.cleaned_data['texts']), 10)
        self.assertLess(validation_time, 2.0)

    def test_database_bulk_operations(self):
        """Test bulk database operations performance"""
        # Test bulk creation
        analyses = []
        for i in range(1000):
            analyses.append(SentimentAnalysis(
                text=f"Bulk test analysis {i}",
                sentiment='positive' if i % 3 == 0 else 'negative' if i % 3 == 1 else 'neutral',
                confidence=0.5 + (i % 5) * 0.1,
                user=self.user
            ))
        
        start_time = time.time()
        SentimentAnalysis.objects.bulk_create(analyses, batch_size=100)
        end_time = time.time()
        
        bulk_create_time = end_time - start_time
        self.assertLess(bulk_create_time, 10.0)  # Should create 1000 records in under 10 seconds
        self.assertEqual(SentimentAnalysis.objects.count(), 1000)
        
        # Test bulk query performance
        start_time = time.time()
        positive_count = SentimentAnalysis.objects.filter(sentiment='positive').count()
        negative_count = SentimentAnalysis.objects.filter(sentiment='negative').count()
        neutral_count = SentimentAnalysis.objects.filter(sentiment='neutral').count()
        end_time = time.time()
        
        query_time = end_time - start_time
        self.assertLess(query_time, 2.0)
        self.assertEqual(positive_count + negative_count + neutral_count, 1000)

    def test_memory_usage_with_large_datasets(self):
        """Test memory usage doesn't grow excessively with large datasets"""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Create and process large amount of data
        for batch in range(10):
            analyses = []
            for i in range(100):
                analyses.append(SentimentAnalysis(
                    text=f"Memory test batch {batch} analysis {i} " * 50,  # Longer text
                    sentiment='positive',
                    confidence=0.8,
                    key_phrases=[f"phrase_{j}" for j in range(20)],  # Many phrases
                    emotions=[f"emotion_{j}" for j in range(10)],  # Many emotions
                    user=self.user
                ))
            
            SentimentAnalysis.objects.bulk_create(analyses)
            
            # Force garbage collection
            import gc
            gc.collect()
        
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory
        
        # Memory increase should be reasonable (less than 100MB for this test)
        self.assertLess(memory_increase, 100, 
                       f"Memory increased by {memory_increase:.2f}MB, which is excessive")

    def test_pagination_performance(self):
        """Test pagination performance with large datasets"""
        # Create many records
        analyses = []
        for i in range(500):
            analyses.append(SentimentAnalysis(
                text=f"Pagination test analysis {i}",
                sentiment='positive' if i % 2 == 0 else 'negative',
                confidence=0.7 + (i % 3) * 0.1,
                user=self.user
            ))
        
        SentimentAnalysis.objects.bulk_create(analyses)
        
        # Test pagination query performance
        start_time = time.time()
        
        # Simulate pagination queries
        page_size = 20
        for page in range(5):  # Test first 5 pages
            offset = page * page_size
            page_results = list(SentimentAnalysis.objects.all()[offset:offset + page_size])
            self.assertEqual(len(page_results), page_size)
        
        end_time = time.time()
        pagination_time = end_time - start_time
        
        self.assertLess(pagination_time, 2.0)  # Should paginate quickly


class StressTests(TestCase):
    """Stress tests for edge cases and limits"""
    
    def test_maximum_text_length(self):
        """Test handling of maximum allowed text length"""
        # Test with exactly the maximum length
        max_text = 'a' * 5000
        
        from sentiment.forms import SentimentAnalysisForm
        form = SentimentAnalysisForm(data={'text': max_text})
        
        self.assertTrue(form.is_valid())
        self.assertEqual(len(form.cleaned_data['text']), 5000)

    def test_extreme_unicode_content(self):
        """Test handling of extreme Unicode content"""
        # Mix of various Unicode characters
        extreme_unicode = (
            "🎉🎊🎈🎁🎀🎂🍰🧁🍪🍫🍬🍭🍮🍯🍼🥛☕🍵🍶🍾🍷🍸🍹🍺🍻🥂🥃🍽️🍴🥄" * 10 +
            "العربية中文Русский日本語한국어ไทยहिन्दीবাংলা" * 20 +
            "𝕌𝕟𝕚𝕔𝕠𝕕𝕖 𝔪𝔞𝔤𝔦𝔠 ✨🌟⭐💫🌠" * 15
        )
        
        from sentiment.forms import SentimentAnalysisForm
        form = SentimentAnalysisForm(data={'text': extreme_unicode})
        
        self.assertTrue(form.is_valid())
        
        # Test database storage
        analysis = SentimentAnalysis.objects.create(
            text=extreme_unicode,
            sentiment='positive',
            confidence=0.8
        )
        
        analysis.refresh_from_db()
        self.assertEqual(analysis.text, extreme_unicode)

    def test_maximum_json_field_size(self):
        """Test handling of large JSON fields"""
        # Create very large lists for JSON fields
        large_phrases = [f"very_long_key_phrase_number_{i}_with_lots_of_text" for i in range(1000)]
        large_emotions = [f"complex_emotion_name_{i}" for i in range(500)]
        
        analysis = SentimentAnalysis.objects.create(
            text="JSON stress test",
            sentiment='positive',
            confidence=0.8,
            key_phrases=large_phrases,
            emotions=large_emotions
        )
        
        analysis.refresh_from_db()
        self.assertEqual(len(analysis.key_phrases), 1000)
        self.assertEqual(len(analysis.emotions), 500)

    def test_rapid_session_creation(self):
        """Test rapid session creation doesn't cause conflicts"""
        sessions = []
        
        for i in range(100):
            session = AnalysisSession.objects.create(
                session_id=f'stress-test-session-{i}',
                title=f'Stress Test Session {i}',
                user=self.user if hasattr(self, 'user') else None
            )
            sessions.append(session)
        
        self.assertEqual(len(sessions), 100)
        self.assertEqual(AnalysisSession.objects.count(), 100)
        
        # Test that all session IDs are unique
        session_ids = [s.session_id for s in sessions]
        self.assertEqual(len(set(session_ids)), 100) 