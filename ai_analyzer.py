"""
AI Analyzer module for extracting metadata using OpenAI API.
"""
import os
import json
import logging
from datetime import datetime
from openai import OpenAI

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AIAnalyzer:
    """Uses OpenAI API to analyze document content and extract metadata."""

    def __init__(self, api_key=None):
        """Initialize the AI analyzer with OpenAI API key."""
        self.api_key = api_key or os.getenv('OPENAI_API_KEY')
        if not self.api_key:
            raise ValueError("OpenAI API key not provided")

        # Initialize OpenAI client with minimal configuration
        try:
            self.client = OpenAI(api_key=self.api_key)
        except TypeError as e:
            # Fallback for version compatibility issues
            logger.warning(f"OpenAI client initialization issue: {e}")
            # Try without any extra parameters
            import openai
            openai.api_key = self.api_key
            self.client = OpenAI(api_key=self.api_key)

    def analyze_content(self, text):
        """
        Analyze text content and extract date, person name, and content description.

        Returns:
            dict: {
                'date': 'YYYY-MM-DD' or None,
                'person_name': str or None,
                'content': str (brief description)
            }
        """
        if not text or not text.strip():
            logger.warning("Empty text provided for analysis")
            return self._get_fallback_metadata("No content to analyze")

        try:
            prompt = self._create_analysis_prompt(text)
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a helpful assistant that extracts metadata from document text. Always respond with valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.3
            )

            result = json.loads(response.choices[0].message.content)
            logger.info(f"AI analysis result: {result}")

            return self._validate_and_clean_result(result)

        except Exception as e:
            logger.error(f"Error analyzing content with OpenAI: {str(e)}")
            return self._get_fallback_metadata("Analysis failed")

    def _create_analysis_prompt(self, text):
        """Create the prompt for OpenAI analysis."""
        # Truncate text if too long (keep first 3000 chars to stay within token limits)
        truncated_text = text[:3000] if len(text) > 3000 else text

        prompt = f"""Analyze the following document text and extract:
1. Date: Any date mentioned in the document (prefer the most relevant date like document date, event date, or creation date). Format as YYYY-MM-DD.
2. Person Name: Any person's name mentioned in the document (prefer the most prominent person, like sender, recipient, or subject of the document).
3. Content: A brief 2-4 word description of what the document is about.

If you cannot find a date, set it to null.
If you cannot find a person's name, set it to null.
Always provide a content description based on the document's topic.

Document text:
{truncated_text}

Respond with JSON in this exact format:
{{
    "date": "YYYY-MM-DD" or null,
    "person_name": "Name" or null,
    "content": "brief description"
}}"""
        return prompt

    def _validate_and_clean_result(self, result):
        """Validate and clean the AI analysis result."""
        # Ensure all required keys exist
        cleaned = {
            'date': result.get('date'),
            'person_name': result.get('person_name'),
            'content': result.get('content', 'document')
        }

        # Validate date format
        if cleaned['date']:
            try:
                datetime.strptime(cleaned['date'], '%Y-%m-%d')
            except ValueError:
                logger.warning(f"Invalid date format: {cleaned['date']}")
                cleaned['date'] = None

        # Clean person name
        if cleaned['person_name']:
            cleaned['person_name'] = self._sanitize_filename_part(cleaned['person_name'])

        # Clean content description
        cleaned['content'] = self._sanitize_filename_part(cleaned['content'])

        # Apply fallbacks for missing data
        if not cleaned['date']:
            cleaned['date'] = datetime.now().strftime('%Y-%m-%d')
            logger.info(f"Using current date as fallback: {cleaned['date']}")

        if not cleaned['person_name']:
            cleaned['person_name'] = 'unknown'
            logger.info("Using 'unknown' as fallback for person name")

        return cleaned

    def _get_fallback_metadata(self, content_desc="document"):
        """Get fallback metadata when analysis fails."""
        return {
            'date': datetime.now().strftime('%Y-%m-%d'),
            'person_name': 'unknown',
            'content': self._sanitize_filename_part(content_desc)
        }

    def _sanitize_filename_part(self, text):
        """Sanitize text for use in filename."""
        if not text:
            return 'unknown'

        # Remove or replace invalid filename characters
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            text = text.replace(char, '')

        # Replace spaces with hyphens, remove extra spaces
        text = '-'.join(text.split())

        # Limit length
        text = text[:50]

        return text.strip('-').lower() or 'unknown'
