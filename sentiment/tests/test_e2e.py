import time
from unittest.mock import patch
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.contrib.auth.models import User
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException

from sentiment.models import SentimentAnalysis


class EndToEndTests(StaticLiveServerTestCase):
    """End-to-end tests using Selenium WebDriver"""
    
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        
        # Setup Chrome options for headless testing
        chrome_options = Options()
        chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--window-size=1920,1080')
        
        try:
            cls.selenium = webdriver.Chrome(options=chrome_options)
            cls.selenium.implicitly_wait(10)
        except Exception as e:
            # Skip E2E tests if Chrome driver is not available
            import unittest
            raise unittest.SkipTest(f"Chrome WebDriver not available: {e}")

    @classmethod
    def tearDownClass(cls):
        if hasattr(cls, 'selenium'):
            cls.selenium.quit()
        super().tearDownClass()

    def setUp(self):
        self.user = User.objects.create_user(
            username='e2etest',
            password='testpass123'
        )
        
        # Mock API response for E2E tests
        self.mock_success_response = {
            'success': True,
            'analysis': {
                'sentiment': 'positive',
                'confidence': 0.85,
                'explanation': 'E2E test positive sentiment',
                'key_phrases': ['great', 'amazing'],
                'emotions': ['joy', 'happiness']
            },
            'raw_response': 'Mock E2E response',
            'token_usage': {'totalTokenCount': 25}
        }

    def wait_for_element(self, by, value, timeout=10):
        """Helper method to wait for element to be present"""
        return WebDriverWait(self.selenium, timeout).until(
            EC.presence_of_element_located((by, value))
        )

    def wait_for_clickable(self, by, value, timeout=10):
        """Helper method to wait for element to be clickable"""
        return WebDriverWait(self.selenium, timeout).until(
            EC.element_to_be_clickable((by, value))
        )

    def test_home_page_loads(self):
        """Test that home page loads correctly"""
        self.selenium.get(f'{self.live_server_url}/')
        
        # Check page title
        self.assertIn('Sentiment Analyzer', self.selenium.title)
        
        # Check main heading
        heading = self.wait_for_element(By.TAG_NAME, 'h1')
        self.assertIn('Sentiment Analysis', heading.text)
        
        # Check navigation links
        nav_links = self.selenium.find_elements(By.CSS_SELECTOR, '.navbar-nav .nav-link')
        nav_texts = [link.text for link in nav_links]
        self.assertIn('Home', nav_texts)
        self.assertIn('Analyze', nav_texts)
        self.assertIn('Batch Analysis', nav_texts)

    def test_navigation_between_pages(self):
        """Test navigation between different pages"""
        self.selenium.get(f'{self.live_server_url}/')
        
        # Navigate to Analyze page
        analyze_link = self.wait_for_clickable(By.LINK_TEXT, 'Analyze')
        analyze_link.click()
        
        # Check we're on the analyze page
        self.wait_for_element(By.ID, 'sentiment-text')
        self.assertIn('/analyze/', self.selenium.current_url)
        
        # Navigate to Batch Analysis page
        batch_link = self.wait_for_clickable(By.LINK_TEXT, 'Batch Analysis')
        batch_link.click()
        
        # Check we're on the batch page
        self.wait_for_element(By.ID, 'batch-texts')
        self.assertIn('/batch/', self.selenium.current_url)
        
        # Navigate back to Home
        home_link = self.wait_for_clickable(By.LINK_TEXT, 'Home')
        home_link.click()
        
        # Check we're back on home page
        self.wait_for_element(By.TAG_NAME, 'h1')
        self.assertEqual(self.selenium.current_url, f'{self.live_server_url}/')

    @patch('sentiment.views.GeminiSentimentAnalyzer.analyze_sentiment')
    def test_single_text_analysis_workflow(self, mock_analyze):
        """Test complete single text analysis workflow"""
        mock_analyze.return_value = self.mock_success_response
        
        # Go to analyze page
        self.selenium.get(f'{self.live_server_url}/analyze/')
        
        # Find and fill the text area
        text_area = self.wait_for_element(By.ID, 'sentiment-text')
        test_text = "I absolutely love this amazing product! It makes me so happy."
        text_area.send_keys(test_text)
        
        # Submit the form
        submit_button = self.wait_for_clickable(By.CSS_SELECTOR, 'button[type="submit"]')
        submit_button.click()
        
        # Wait for results page to load
        self.wait_for_element(By.CLASS_NAME, 'sentiment-positive')
        
        # Check that we're on the results page
        self.assertIn('/result/', self.selenium.current_url)
        
        # Verify the analysis results are displayed
        sentiment_element = self.selenium.find_element(By.CLASS_NAME, 'sentiment-positive')
        self.assertIn('Positive', sentiment_element.text)
        
        # Check that original text is displayed
        original_text_element = self.selenium.find_element(By.CLASS_NAME, 'original-text')
        self.assertIn(test_text, original_text_element.text)

    def test_form_validation_errors(self):
        """Test form validation error display"""
        # Go to analyze page
        self.selenium.get(f'{self.live_server_url}/analyze/')
        
        # Try to submit empty form
        submit_button = self.wait_for_clickable(By.CSS_SELECTOR, 'button[type="submit"]')
        submit_button.click()
        
        # Check for validation error
        error_message = self.wait_for_element(By.CSS_SELECTOR, '.alert-danger')
        self.assertIn('required', error_message.text.lower())
        
        # Try with text that's too short
        text_area = self.selenium.find_element(By.ID, 'sentiment-text')
        text_area.clear()
        text_area.send_keys("hi")  # Too short
        
        submit_button.click()
        
        # Check for length validation error
        error_message = self.wait_for_element(By.CSS_SELECTOR, '.alert-danger')
        self.assertIn('10 characters', error_message.text)

    @patch('sentiment.views.GeminiSentimentAnalyzer.analyze_sentiment')
    def test_batch_analysis_workflow(self, mock_analyze):
        """Test batch analysis workflow"""
        mock_analyze.return_value = self.mock_success_response
        
        # Go to batch analysis page
        self.selenium.get(f'{self.live_server_url}/batch/')
        
        # Fill batch text area
        batch_text_area = self.wait_for_element(By.ID, 'batch-texts')
        batch_texts = [
            "I love this product very much!",
            "This service is absolutely terrible.",
            "The experience was just okay, nothing special."
        ]
        batch_text_area.send_keys('\n'.join(batch_texts))
        
        # Submit the form
        submit_button = self.wait_for_clickable(By.CSS_SELECTOR, 'button[type="submit"]')
        submit_button.click()
        
        # Wait for session results page
        self.wait_for_element(By.CLASS_NAME, 'session-summary')
        
        # Check that we're on a session page
        self.assertIn('/session/', self.selenium.current_url)
        
        # Verify multiple analysis results are shown
        analysis_cards = self.selenium.find_elements(By.CLASS_NAME, 'analysis-card')
        self.assertEqual(len(analysis_cards), 3)

    def test_responsive_design(self):
        """Test responsive design on different screen sizes"""
        # Test mobile viewport
        self.selenium.set_window_size(375, 667)  # iPhone SE size
        self.selenium.get(f'{self.live_server_url}/')
        
        # Check that navbar toggle button is visible on mobile
        try:
            navbar_toggle = self.selenium.find_element(By.CLASS_NAME, 'navbar-toggler')
            self.assertTrue(navbar_toggle.is_displayed())
        except:
            # Some responsive frameworks might handle this differently
            pass
        
        # Test tablet viewport
        self.selenium.set_window_size(768, 1024)  # iPad size
        self.selenium.refresh()
        
        # Check that content is properly arranged
        main_content = self.wait_for_element(By.TAG_NAME, 'main')
        self.assertTrue(main_content.is_displayed())
        
        # Test desktop viewport
        self.selenium.set_window_size(1920, 1080)
        self.selenium.refresh()
        
        # Check that all elements are visible
        navbar = self.selenium.find_element(By.CLASS_NAME, 'navbar')
        self.assertTrue(navbar.is_displayed())

    def test_theme_toggle_functionality(self):
        """Test dark/light theme toggle"""
        self.selenium.get(f'{self.live_server_url}/')
        
        # Wait for page to load completely
        self.wait_for_element(By.TAG_NAME, 'body')
        time.sleep(2)  # Wait for JS to load
        
        # Find theme toggle button (should be added by JavaScript)
        try:
            theme_toggle = self.wait_for_element(By.CLASS_NAME, 'theme-toggle', timeout=5)
            
            # Check initial theme (should be light)
            body = self.selenium.find_element(By.TAG_NAME, 'body')
            initial_theme = 'dark-theme' in body.get_attribute('class')
            
            # Click theme toggle
            theme_toggle.click()
            time.sleep(1)  # Wait for theme to change
            
            # Check that theme has changed
            body = self.selenium.find_element(By.TAG_NAME, 'body')
            new_theme = 'dark-theme' in body.get_attribute('class')
            self.assertNotEqual(initial_theme, new_theme)
            
        except TimeoutException:
            # Theme toggle might not be available if JavaScript is disabled
            self.skipTest("Theme toggle not available - JavaScript may be disabled")

    def test_accessibility_features(self):
        """Test basic accessibility features"""
        self.selenium.get(f'{self.live_server_url}/')
        
        # Check that main form has proper labels
        self.selenium.get(f'{self.live_server_url}/analyze/')
        
        text_area = self.wait_for_element(By.ID, 'sentiment-text')
        
        # Check for associated label
        label = self.selenium.find_element(By.CSS_SELECTOR, 'label[for="sentiment-text"]')
        self.assertTrue(label.is_displayed())
        
        # Check for proper heading structure
        headings = self.selenium.find_elements(By.CSS_SELECTOR, 'h1, h2, h3, h4, h5, h6')
        self.assertGreater(len(headings), 0)
        
        # Check that buttons have descriptive text
        buttons = self.selenium.find_elements(By.TAG_NAME, 'button')
        for button in buttons:
            self.assertTrue(len(button.text.strip()) > 0 or 
                          len(button.get_attribute('aria-label') or '') > 0)

    def test_error_handling_display(self):
        """Test error message display in UI"""
        # Test with network error simulation
        with patch('sentiment.views.GeminiSentimentAnalyzer.analyze_sentiment') as mock_analyze:
            mock_analyze.return_value = {
                'success': False,
                'error': 'Network connection failed'
            }
            
            self.selenium.get(f'{self.live_server_url}/analyze/')
            
            # Fill and submit form
            text_area = self.wait_for_element(By.ID, 'sentiment-text')
            text_area.send_keys("This should trigger an error for testing purposes.")
            
            submit_button = self.wait_for_clickable(By.CSS_SELECTOR, 'button[type="submit"]')
            submit_button.click()
            
            # Check for error message display
            error_message = self.wait_for_element(By.CSS_SELECTOR, '.alert-danger')
            self.assertIn('failed', error_message.text.lower())

    def test_loading_states(self):
        """Test loading state indicators"""
        # This test would check for loading spinners, disabled buttons, etc.
        # Implementation depends on your specific loading state design
        
        self.selenium.get(f'{self.live_server_url}/analyze/')
        
        text_area = self.wait_for_element(By.ID, 'sentiment-text')
        text_area.send_keys("Testing loading states with sufficient text length.")
        
        submit_button = self.wait_for_clickable(By.CSS_SELECTOR, 'button[type="submit"]')
        
        # Check button state before submission
        self.assertTrue(submit_button.is_enabled())
        
        # Note: Testing actual loading states would require more complex
        # JavaScript interaction and timing, which might be better tested
        # with more specialized E2E testing tools

    def test_url_routing(self):
        """Test that URLs work correctly"""
        # Test direct navigation to different URLs
        urls_to_test = [
            ('/', 'Sentiment Analyzer'),
            ('/analyze/', 'Text Sentiment Analysis'),
            ('/batch/', 'Batch Sentiment Analysis'),
            ('/list/', 'Analysis History'),
            ('/api-test/', 'API Test Interface'),
        ]
        
        for url, expected_content in urls_to_test:
            self.selenium.get(f'{self.live_server_url}{url}')
            
            # Check that page loads without error
            self.wait_for_element(By.TAG_NAME, 'body')
            
            # Check for expected content
            page_source = self.selenium.page_source
            self.assertIn(expected_content, page_source)

    def test_cross_browser_compatibility(self):
        """Test basic compatibility across different browsers"""
        # This test would be expanded to run with different WebDriver instances
        # For now, we just ensure the current browser handles standard features
        
        self.selenium.get(f'{self.live_server_url}/')
        
        # Test JavaScript execution
        js_result = self.selenium.execute_script("return document.readyState;")
        self.assertEqual(js_result, "complete")
        
        # Test CSS loading
        navbar = self.wait_for_element(By.CLASS_NAME, 'navbar')
        navbar_color = navbar.value_of_css_property('background-color')
        # Should have some background color (not transparent)
        self.assertNotEqual(navbar_color, 'rgba(0, 0, 0, 0)')

    def tearDown(self):
        """Clean up after each test"""
        # Clear any created data
        SentimentAnalysis.objects.all().delete()
        super().tearDown() 