from django.test import TestCase
from django.contrib.auth.models import User

from sentiment.forms import (
    SentimentAnalysisForm,
    BatchSentimentAnalysisForm,
    AnalysisSessionForm,
    SentimentFilterForm,
    FeedbackForm
)
from sentiment.models import AnalysisSession


class SentimentAnalysisFormTests(TestCase):
    """Tests for SentimentAnalysisForm"""

    def test_valid_form(self):
        """Test form with valid data"""
        form_data = {
            'text': 'I love this amazing product! It makes me so happy.'
        }
        form = SentimentAnalysisForm(data=form_data)
        
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['text'], form_data['text'])

    def test_empty_text(self):
        """Test form with empty text"""
        form = SentimentAnalysisForm(data={'text': ''})
        
        self.assertFalse(form.is_valid())
        self.assertIn('text', form.errors)
        self.assertIn('required', str(form.errors['text']))

    def test_text_too_short(self):
        """Test form with text too short"""
        form = SentimentAnalysisForm(data={'text': 'hi'})
        
        self.assertFalse(form.is_valid())
        self.assertIn('text', form.errors)
        self.assertIn('10 characters', str(form.errors['text']))

    def test_text_too_long(self):
        """Test form with text too long"""
        long_text = 'a' * 5001  # Exceeds 5000 character limit
        form = SentimentAnalysisForm(data={'text': long_text})
        
        self.assertFalse(form.is_valid())
        self.assertIn('text', form.errors)
        self.assertIn('5000 characters', str(form.errors['text']))

    def test_text_only_numbers(self):
        """Test form with only numbers"""
        form = SentimentAnalysisForm(data={'text': '1234567890'})
        
        self.assertFalse(form.is_valid())
        self.assertIn('text', form.errors)
        self.assertIn('meaningful text', str(form.errors['text']))

    def test_text_only_spaces(self):
        """Test form with only spaces"""
        form = SentimentAnalysisForm(data={'text': '          '})
        
        self.assertFalse(form.is_valid())
        self.assertIn('text', form.errors)
        self.assertIn('meaningful characters', str(form.errors['text']))

    def test_text_whitespace_cleaning(self):
        """Test that excessive whitespace is cleaned"""
        form_data = {
            'text': '  I    love   this   product!   '
        }
        form = SentimentAnalysisForm(data=form_data)
        
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['text'], 'I love this product!')

    def test_unicode_and_emoji_text(self):
        """Test form with Unicode and emoji content"""
        unicode_text = "I love this! 😍❤️ سلام خوبی؟ 你好"
        form = SentimentAnalysisForm(data={'text': unicode_text})
        
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['text'], unicode_text)

    def test_html_content_text(self):
        """Test form with HTML content"""
        html_text = "<script>alert('xss')</script>I love this <b>product</b>!"
        form = SentimentAnalysisForm(data={'text': html_text})
        
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['text'], html_text)

    def test_mixed_sentiment_text(self):
        """Test form with mixed sentiment text"""
        mixed_text = "I love the design but hate the performance and the price is okay"
        form = SentimentAnalysisForm(data={'text': mixed_text})
        
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['text'], mixed_text)

    def test_punctuation_heavy_text(self):
        """Test form with lots of punctuation"""
        punctuation_text = "!!!!!!!!!!!!!???????"
        form = SentimentAnalysisForm(data={'text': punctuation_text})
        
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['text'], punctuation_text)

    def test_form_widget_attributes(self):
        """Test form widget has correct attributes"""
        form = SentimentAnalysisForm()
        text_widget = form.fields['text'].widget
        
        self.assertEqual(text_widget.attrs['class'], 'form-control')
        self.assertIn('placeholder', text_widget.attrs)
        self.assertEqual(text_widget.attrs['rows'], 4)
        self.assertEqual(text_widget.attrs['maxlength'], 5000)
        self.assertEqual(text_widget.attrs['id'], 'sentiment-text')


class BatchSentimentAnalysisFormTests(TestCase):
    """Tests for BatchSentimentAnalysisForm"""

    def test_valid_batch_form(self):
        """Test form with valid batch data"""
        batch_text = "I love this product!\nThis is okay.\nI hate this service!"
        form = BatchSentimentAnalysisForm(data={'texts': batch_text})
        
        self.assertTrue(form.is_valid())
        expected_texts = [
            "I love this product!",
            "This is okay.",
            "I hate this service!"
        ]
        self.assertEqual(form.cleaned_data['texts'], expected_texts)

    def test_single_text_batch(self):
        """Test form with single text in batch"""
        form = BatchSentimentAnalysisForm(data={'texts': 'Single text analysis'})
        
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['texts'], ['Single text analysis'])

    def test_empty_batch_texts(self):
        """Test form with empty batch texts"""
        form = BatchSentimentAnalysisForm(data={'texts': ''})
        
        self.assertFalse(form.is_valid())
        self.assertIn('texts', form.errors)
        self.assertIn('at least one text', str(form.errors['texts']))

    def test_too_many_texts(self):
        """Test form with too many texts"""
        texts = '\n'.join([f'Text number {i}' for i in range(15)])  # 15 texts, max is 10
        form = BatchSentimentAnalysisForm(data={'texts': texts})
        
        self.assertFalse(form.is_valid())
        self.assertIn('texts', form.errors)
        self.assertIn('Maximum 10 texts', str(form.errors['texts']))

    def test_text_too_short_in_batch(self):
        """Test form with text too short in batch"""
        batch_text = "I love this product!\nhi\nThis is a longer text"
        form = BatchSentimentAnalysisForm(data={'texts': batch_text})
        
        self.assertFalse(form.is_valid())
        self.assertIn('texts', form.errors)
        self.assertIn('Text #2 must be at least 10 characters', str(form.errors['texts']))

    def test_text_too_long_in_batch(self):
        """Test form with text too long in batch"""
        long_text = 'a' * 1001  # Exceeds 1000 character limit for batch
        batch_text = f"I love this product!\n{long_text}\nThis is okay"
        form = BatchSentimentAnalysisForm(data={'texts': batch_text})
        
        self.assertFalse(form.is_valid())
        self.assertIn('texts', form.errors)
        self.assertIn('Text #2 cannot exceed 1000 characters', str(form.errors['texts']))

    def test_empty_lines_ignored(self):
        """Test that empty lines are ignored"""
        batch_text = "I love this product!\n\n\nThis is okay.\n\nI hate this!"
        form = BatchSentimentAnalysisForm(data={'texts': batch_text})
        
        self.assertTrue(form.is_valid())
        expected_texts = [
            "I love this product!",
            "This is okay.",
            "I hate this!"
        ]
        self.assertEqual(form.cleaned_data['texts'], expected_texts)

    def test_whitespace_trimming(self):
        """Test that whitespace is trimmed from each line"""
        batch_text = "  I love this product!  \n  This is okay.  \n  I hate this!  "
        form = BatchSentimentAnalysisForm(data={'texts': batch_text})
        
        self.assertTrue(form.is_valid())
        expected_texts = [
            "I love this product!",
            "This is okay.",
            "I hate this!"
        ]
        self.assertEqual(form.cleaned_data['texts'], expected_texts)

    def test_unicode_in_batch(self):
        """Test Unicode content in batch"""
        batch_text = "I love this product! 😍\nسلام خوبی دوست عزیز؟\n你好 world, how are you?"
        form = BatchSentimentAnalysisForm(data={'texts': batch_text})
        
        self.assertTrue(form.is_valid())
        self.assertEqual(len(form.cleaned_data['texts']), 3)

    def test_form_widget_attributes(self):
        """Test form widget has correct attributes"""
        form = BatchSentimentAnalysisForm()
        texts_widget = form.fields['texts'].widget
        
        self.assertEqual(texts_widget.attrs['class'], 'form-control')
        self.assertEqual(texts_widget.attrs['rows'], 8)
        self.assertEqual(texts_widget.attrs['id'], 'batch-texts')


class AnalysisSessionFormTests(TestCase):
    """Tests for AnalysisSessionForm"""

    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )

    def test_valid_session_form(self):
        """Test form with valid session data"""
        form_data = {
            'title': 'My Analysis Session',
            'description': 'A comprehensive analysis of customer feedback'
        }
        form = AnalysisSessionForm(data=form_data)
        
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['title'], form_data['title'])
        self.assertEqual(form.cleaned_data['description'], form_data['description'])

    def test_empty_form_valid(self):
        """Test that empty form is valid (all fields optional)"""
        form = AnalysisSessionForm(data={})
        
        self.assertTrue(form.is_valid())

    def test_only_title_valid(self):
        """Test form with only title"""
        form = AnalysisSessionForm(data={'title': 'Test Session'})
        
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['title'], 'Test Session')
        self.assertEqual(form.cleaned_data['description'], '')

    def test_only_description_valid(self):
        """Test form with only description"""
        form = AnalysisSessionForm(data={'description': 'Test description'})
        
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['title'], '')
        self.assertEqual(form.cleaned_data['description'], 'Test description')

    def test_title_max_length(self):
        """Test title max length validation"""
        long_title = 'a' * 201  # Exceeds 200 character limit
        form = AnalysisSessionForm(data={'title': long_title})
        
        self.assertFalse(form.is_valid())
        self.assertIn('title', form.errors)

    def test_unicode_in_session_fields(self):
        """Test Unicode content in session fields"""
        form_data = {
            'title': 'Session 测试 😊',
            'description': 'Description with Unicode: سلام'
        }
        form = AnalysisSessionForm(data=form_data)
        
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['title'], form_data['title'])

    def test_form_widget_attributes(self):
        """Test form widgets have correct attributes"""
        form = AnalysisSessionForm()
        
        title_widget = form.fields['title'].widget
        self.assertEqual(title_widget.attrs['class'], 'form-control')
        self.assertEqual(title_widget.attrs['maxlength'], '200')
        
        desc_widget = form.fields['description'].widget
        self.assertEqual(desc_widget.attrs['class'], 'form-control')
        self.assertEqual(desc_widget.attrs['rows'], 3)

    def test_fields_not_required(self):
        """Test that all fields are marked as not required"""
        form = AnalysisSessionForm()
        
        for field in form.fields.values():
            self.assertFalse(field.required)


class SentimentFilterFormTests(TestCase):
    """Tests for SentimentFilterForm"""

    def test_valid_filter_form(self):
        """Test form with valid filter data"""
        form_data = {
            'sentiment': 'positive',
            'confidence_level': 'high',
            'date_from': '2023-01-01',
            'date_to': '2023-12-31',
            'search_text': 'product'
        }
        form = SentimentFilterForm(data=form_data)
        
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['sentiment'], 'positive')
        self.assertEqual(form.cleaned_data['confidence_level'], 'high')
        self.assertEqual(form.cleaned_data['search_text'], 'product')

    def test_empty_filter_form(self):
        """Test that empty form is valid"""
        form = SentimentFilterForm(data={})
        
        self.assertTrue(form.is_valid())
        for field_name in form.cleaned_data:
            self.assertFalse(form.cleaned_data[field_name])

    def test_sentiment_choices(self):
        """Test sentiment filter choices"""
        valid_sentiments = ['', 'positive', 'negative', 'neutral', 'unknown']
        
        for sentiment in valid_sentiments:
            form = SentimentFilterForm(data={'sentiment': sentiment})
            self.assertTrue(form.is_valid())

    def test_confidence_level_choices(self):
        """Test confidence level filter choices"""
        valid_levels = ['', 'high', 'medium', 'low', 'very_low']
        
        for level in valid_levels:
            form = SentimentFilterForm(data={'confidence_level': level})
            self.assertTrue(form.is_valid())

    def test_invalid_sentiment_choice(self):
        """Test invalid sentiment choice"""
        form = SentimentFilterForm(data={'sentiment': 'invalid_sentiment'})
        
        self.assertFalse(form.is_valid())
        self.assertIn('sentiment', form.errors)

    def test_invalid_confidence_level_choice(self):
        """Test invalid confidence level choice"""
        form = SentimentFilterForm(data={'confidence_level': 'invalid_level'})
        
        self.assertFalse(form.is_valid())
        self.assertIn('confidence_level', form.errors)

    def test_date_validation(self):
        """Test date field validation"""
        # Valid dates
        form = SentimentFilterForm(data={
            'date_from': '2023-01-01',
            'date_to': '2023-12-31'
        })
        self.assertTrue(form.is_valid())
        
        # Invalid date format
        form = SentimentFilterForm(data={'date_from': 'invalid-date'})
        self.assertFalse(form.is_valid())
        self.assertIn('date_from', form.errors)

    def test_search_text_unicode(self):
        """Test search text with Unicode"""
        form = SentimentFilterForm(data={'search_text': 'продукт 测试 😊'})
        
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['search_text'], 'продукт 测试 😊')

    def test_form_widget_classes(self):
        """Test form widgets have correct CSS classes"""
        form = SentimentFilterForm()
        
        self.assertEqual(form.fields['sentiment'].widget.attrs['class'], 'form-select')
        self.assertEqual(form.fields['confidence_level'].widget.attrs['class'], 'form-select')
        self.assertEqual(form.fields['date_from'].widget.attrs['class'], 'form-control')
        self.assertEqual(form.fields['date_to'].widget.attrs['class'], 'form-control')
        self.assertEqual(form.fields['search_text'].widget.attrs['class'], 'form-control')


class FeedbackFormTests(TestCase):
    """Tests for FeedbackForm"""

    def test_valid_feedback_form(self):
        """Test form with valid feedback data"""
        form_data = {
            'analysis_id': 123,
            'rating': 5,
            'comments': 'Great analysis! Very accurate results.'
        }
        form = FeedbackForm(data=form_data)
        
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['analysis_id'], 123)
        self.assertEqual(form.cleaned_data['rating'], '5')
        self.assertEqual(form.cleaned_data['comments'], form_data['comments'])

    def test_feedback_without_comments(self):
        """Test feedback form without comments"""
        form_data = {
            'analysis_id': 123,
            'rating': 4
        }
        form = FeedbackForm(data=form_data)
        
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['comments'], '')

    def test_missing_analysis_id(self):
        """Test form without analysis_id"""
        form_data = {
            'rating': 5,
            'comments': 'Great!'
        }
        form = FeedbackForm(data=form_data)
        
        self.assertFalse(form.is_valid())
        self.assertIn('analysis_id', form.errors)

    def test_missing_rating(self):
        """Test form without rating"""
        form_data = {
            'analysis_id': 123,
            'comments': 'Great!'
        }
        form = FeedbackForm(data=form_data)
        
        self.assertFalse(form.is_valid())
        self.assertIn('rating', form.errors)

    def test_invalid_rating_choice(self):
        """Test form with invalid rating choice"""
        form_data = {
            'analysis_id': 123,
            'rating': 6  # Invalid, should be 1-5
        }
        form = FeedbackForm(data=form_data)
        
        self.assertFalse(form.is_valid())
        self.assertIn('rating', form.errors)

    def test_rating_choices(self):
        """Test all valid rating choices"""
        valid_ratings = [1, 2, 3, 4, 5]
        
        for rating in valid_ratings:
            form_data = {
                'analysis_id': 123,
                'rating': rating
            }
            form = FeedbackForm(data=form_data)
            self.assertTrue(form.is_valid(), f"Rating {rating} should be valid")

    def test_unicode_comments(self):
        """Test feedback with Unicode comments"""
        form_data = {
            'analysis_id': 123,
            'rating': 5,
            'comments': 'Excellent! 很好 👍 Отлично!'
        }
        form = FeedbackForm(data=form_data)
        
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['comments'], form_data['comments'])

    def test_long_comments(self):
        """Test feedback with very long comments"""
        long_comment = 'This is a very long comment. ' * 100
        form_data = {
            'analysis_id': 123,
            'rating': 4,
            'comments': long_comment
        }
        form = FeedbackForm(data=form_data)
        
        self.assertTrue(form.is_valid())  # Should accept long comments

    def test_html_in_comments(self):
        """Test feedback with HTML in comments"""
        form_data = {
            'analysis_id': 123,
            'rating': 3,
            'comments': 'The analysis was <b>good</b> but could be <i>better</i>.'
        }
        form = FeedbackForm(data=form_data)
        
        self.assertTrue(form.is_valid())
        self.assertEqual(form.cleaned_data['comments'], form_data['comments'])

    def test_form_widget_attributes(self):
        """Test form widgets have correct attributes"""
        form = FeedbackForm()
        
        # Analysis ID should be hidden
        analysis_id_widget = form.fields['analysis_id'].widget
        self.assertEqual(analysis_id_widget.__class__.__name__, 'HiddenInput')
        
        # Rating should be radio select
        rating_widget = form.fields['rating'].widget
        self.assertEqual(rating_widget.__class__.__name__, 'RadioSelect')
        self.assertEqual(rating_widget.attrs['class'], 'form-check-input')
        
        # Comments should be textarea
        comments_widget = form.fields['comments'].widget
        self.assertEqual(comments_widget.__class__.__name__, 'Textarea')
        self.assertEqual(comments_widget.attrs['class'], 'form-control')
        self.assertEqual(comments_widget.attrs['rows'], 3) 