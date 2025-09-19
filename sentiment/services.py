import requests
import json
from django.conf import settings


class GeminiSentimentAnalyzer:
    """Service class for analyzing sentiment using Google's Gemini API"""
    
    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY
        self.base_url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent"
        
    def analyze_sentiment(self, text):
        """
        Analyze sentiment of given text using Gemini API
        
        Args:
            text (str): Text to analyze
            
        Returns:
            dict: Analysis results with sentiment, confidence, and explanation
        """
        if not self.api_key:
            raise ValueError("Gemini API key not configured")
            
        prompt = f"""
        Analyze the sentiment of the following text and provide a structured response:
        
        Text: "{text}"
        
        Please provide your analysis in the following JSON format:
        {{
            "sentiment": "positive/negative/neutral",
            "confidence": 0.85,
            "explanation": "Brief explanation of why this sentiment was determined",
            "key_phrases": ["phrase1", "phrase2"],
            "emotions": ["joy", "anger", "fear", etc.]
        }}
        
        Make sure the confidence is a decimal between 0 and 1, and provide specific emotions detected.
        """
        
        headers = {
            "Content-Type": "application/json",
            "X-goog-api-key": self.api_key
        }
        
        payload = {
            "contents": [
                {
                    "parts": [
                        {
                            "text": prompt
                        }
                    ]
                }
            ]
        }
        
        try:
            response = requests.post(self.base_url, headers=headers, json=payload)
            response.raise_for_status()
            
            result = response.json()
            
            if 'candidates' in result and len(result['candidates']) > 0:
                content = result['candidates'][0]['content']['parts'][0]['text']
                
                # Try to extract JSON from the response
                try:
                    # Find JSON in the response
                    start_idx = content.find('{')
                    end_idx = content.rfind('}') + 1
                    
                    if start_idx != -1 and end_idx != -1:
                        json_str = content[start_idx:end_idx]
                        analysis = json.loads(json_str)
                        
                        # Validate required fields
                        required_fields = ['sentiment', 'confidence', 'explanation']
                        for field in required_fields:
                            if field not in analysis:
                                analysis[field] = 'unknown' if field != 'confidence' else 0.5
                                
                        return {
                            'success': True,
                            'analysis': analysis,
                            'raw_response': content,
                            'token_usage': result.get('usageMetadata', {})
                        }
                    else:
                        # Fallback: parse manually
                        return self._parse_fallback_response(content)
                        
                except json.JSONDecodeError:
                    return self._parse_fallback_response(content)
            else:
                return {
                    'success': False,
                    'error': 'No response from Gemini API',
                    'raw_response': result
                }
                
        except requests.exceptions.RequestException as e:
            return {
                'success': False,
                'error': f'API request failed: {str(e)}',
                'raw_response': None
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Unexpected error: {str(e)}',
                'raw_response': None
            }
    
    def _parse_fallback_response(self, content):
        """Fallback parser when JSON extraction fails"""
        # Simple keyword-based sentiment detection as fallback
        content_lower = content.lower()
        
        positive_words = ['positive', 'good', 'great', 'excellent', 'happy', 'joy']
        negative_words = ['negative', 'bad', 'terrible', 'sad', 'angry', 'hate']
        
        pos_count = sum(1 for word in positive_words if word in content_lower)
        neg_count = sum(1 for word in negative_words if word in content_lower)
        
        if pos_count > neg_count:
            sentiment = 'positive'
            confidence = min(0.7, 0.5 + pos_count * 0.1)
        elif neg_count > pos_count:
            sentiment = 'negative'
            confidence = min(0.7, 0.5 + neg_count * 0.1)
        else:
            sentiment = 'neutral'
            confidence = 0.5
            
        return {
            'success': True,
            'analysis': {
                'sentiment': sentiment,
                'confidence': confidence,
                'explanation': f'Fallback analysis based on content keywords',
                'key_phrases': [],
                'emotions': []
            },
            'raw_response': content,
            'token_usage': {}
        }
    
    def batch_analyze(self, texts):
        """
        Analyze multiple texts in batch
        
        Args:
            texts (list): List of texts to analyze
            
        Returns:
            list: List of analysis results
        """
        results = []
        for text in texts:
            result = self.analyze_sentiment(text)
            results.append(result)
        return results 