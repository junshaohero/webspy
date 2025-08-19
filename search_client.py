"""Search API client for WebSpy"""

import requests
import logging
from typing import Dict, Optional, List
from urllib.parse import urlencode, quote
import json
from datetime import datetime
import time

from config import Config

logger = logging.getLogger(__name__)


class SearchClient:
    """Client for search API integration"""
    
    def __init__(self):
        self.base_url = Config.SEARCH_API_URL
        self.default_params = {
            'language': Config.SEARCH_LANGUAGE,
            'time_range': Config.SEARCH_TIME_RANGE,
            'safesearch': Config.SEARCH_SAFESEARCH,
            'categories': Config.SEARCH_CATEGORIES
        }
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def search_domain(self, domain: str, time_range: str = None) -> Dict:
        """
        Search for a specific domain
        
        Args:
            domain: Domain to search (e.g., 'example.com')
            time_range: Time range for search (default from config)
        
        Returns:
            Dictionary with search results
        """
        try:
            # Prepare search query
            query = f"site:{domain}"
            
            # Prepare parameters
            params = self.default_params.copy()
            params['q'] = query
            if time_range:
                params['time_range'] = time_range
            
            # Make request
            logger.info(f"Searching for domain: {domain}")
            response = self._make_request(params)
            
            if response:
                # Parse results
                results = self._parse_results(response, domain)
                logger.info(f"Found {results['total_results']} results for {domain}")
                return results
            else:
                logger.error(f"Failed to get search results for {domain}")
                return {
                    'domain': domain,
                    'total_results': 0,
                    'results': [],
                    'error': 'Failed to retrieve search results'
                }
                
        except Exception as e:
            logger.error(f"Error searching domain {domain}: {e}")
            return {
                'domain': domain,
                'total_results': 0,
                'results': [],
                'error': str(e)
            }
    
    def _make_request(self, params: Dict, max_retries: int = 3) -> Optional[Dict]:
        """
        Make HTTP request with retry logic
        
        Args:
            params: Query parameters
            max_retries: Maximum number of retry attempts
        
        Returns:
            Response data or None if failed
        """
        for attempt in range(max_retries):
            try:
                # Build URL with parameters
                url = f"{self.base_url}?{urlencode(params)}"
                
                # Make request
                response = self.session.get(url, timeout=30)
                response.raise_for_status()
                
                # Try to parse JSON response
                try:
                    return response.json()
                except json.JSONDecodeError:
                    # If not JSON, return text wrapped in dict
                    return {'html': response.text}
                    
            except requests.exceptions.RequestException as e:
                logger.warning(f"Request attempt {attempt + 1} failed: {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff
                else:
                    logger.error(f"All request attempts failed")
                    return None
        
        return None
    
    def _parse_results(self, response_data: Dict, domain: str) -> Dict:
        """
        Parse search results from API response
        
        Args:
            response_data: Raw response data
            domain: Domain that was searched
        
        Returns:
            Parsed results dictionary
        """
        results = {
            'domain': domain,
            'search_date': datetime.now().strftime('%Y-%m-%d'),
            'total_results': 0,
            'results': [],
            'raw_response': response_data
        }
        
        try:
            # Try to extract results based on response structure
            if isinstance(response_data, dict):
                # Check for common result keys
                if 'results' in response_data:
                    results['results'] = response_data['results']
                    results['total_results'] = len(response_data['results'])
                elif 'items' in response_data:
                    results['results'] = response_data['items']
                    results['total_results'] = len(response_data['items'])
                elif 'html' in response_data:
                    # Parse HTML response
                    results['total_results'] = self._extract_count_from_html(response_data['html'])
                    results['results'] = self._extract_results_from_html(response_data['html'])
                    
                # Check for total count in response
                if 'total' in response_data:
                    results['total_results'] = response_data['total']
                elif 'count' in response_data:
                    results['total_results'] = response_data['count']
                elif 'totalResults' in response_data:
                    results['total_results'] = response_data['totalResults']
                    
        except Exception as e:
            logger.error(f"Error parsing results: {e}")
        
        return results
    
    def _extract_count_from_html(self, html: str) -> int:
        """
        Extract result count from HTML response
        
        Args:
            html: HTML content
        
        Returns:
            Number of results found
        """
        try:
            # Simple extraction - look for result count patterns
            import re
            
            # Common patterns for result counts
            patterns = [
                r'(\d+)\s+results?',
                r'About\s+(\d+)\s+results?',
                r'Found\s+(\d+)\s+results?',
                r'Showing\s+\d+-\d+\s+of\s+(\d+)',
                r'"totalResults":\s*(\d+)',
                r'total["\']?:\s*(\d+)'
            ]
            
            for pattern in patterns:
                match = re.search(pattern, html, re.IGNORECASE)
                if match:
                    count = int(match.group(1).replace(',', ''))
                    return count
            
            # If no count found, count result items
            # For SearXNG, count article.result elements
            result_count = html.count('article class="result')
            if result_count == 0:
                result_count = html.count('class="result"') or html.count('search-result') or html.count('<article')
            return result_count
            
        except Exception as e:
            logger.error(f"Error extracting count from HTML: {e}")
            return 0
    
    def _extract_results_from_html(self, html: str) -> List[Dict]:
        """
        Extract individual results from HTML
        
        Args:
            html: HTML content
        
        Returns:
            List of result dictionaries
        """
        results = []
        try:
            # Simple extraction using BeautifulSoup if available
            try:
                from bs4 import BeautifulSoup
                soup = BeautifulSoup(html, 'html.parser')
                
                # Look for common result containers
                result_selectors = [
                    'article.result',  # SearXNG uses this
                    'div.result',
                    'div.search-result',
                    'article',
                    'div.g',  # Google-style
                    'li.result'
                ]
                
                for selector in result_selectors:
                    items = soup.select(selector)
                    if items:
                        for item in items[:20]:  # Increased limit to get more results
                            result = {}
                            
                            # For SearXNG specific format
                            if 'article.result' in selector:
                                # Extract title from h3 > a
                                title_elem = item.select_one('h3 > a')
                                if title_elem:
                                    result['title'] = title_elem.get_text(strip=True)
                                    result['url'] = title_elem.get('href')
                                
                                # Extract snippet from p.content
                                snippet_elem = item.select_one('p.content')
                                if snippet_elem:
                                    # Remove the source span at the end
                                    text = snippet_elem.get_text(strip=True)
                                    # Remove engine name (e.g., "google" at the end)
                                    if text:
                                        parts = text.rsplit('\n', 1)
                                        result['snippet'] = parts[0].strip() if parts else text
                            else:
                                # Generic extraction for other formats
                                # Extract title
                                title_elem = item.select_one('h2, h3, a.title, .result-title')
                                if title_elem:
                                    result['title'] = title_elem.get_text(strip=True)
                                
                                # Extract URL
                                link_elem = item.select_one('a[href]')
                                if link_elem:
                                    result['url'] = link_elem.get('href')
                                
                                # Extract snippet
                                snippet_elem = item.select_one('.snippet, .description, p')
                                if snippet_elem:
                                    result['snippet'] = snippet_elem.get_text(strip=True)[:200]
                            
                            # Only add if we have at least URL and title
                            if result.get('url') and result.get('title'):
                                results.append(result)
                        break
                        
            except ImportError:
                # BeautifulSoup not available, use regex
                import re
                
                # Extract URLs
                url_pattern = r'href=["\']([^"\']+)["\']'
                urls = re.findall(url_pattern, html)
                
                for i, url in enumerate(urls[:10]):
                    if 'http' in url:
                        results.append({
                            'url': url,
                            'title': f'Result {i+1}',
                            'snippet': ''
                        })
                        
        except Exception as e:
            logger.error(f"Error extracting results from HTML: {e}")
        
        return results
    
    def batch_search(self, domains: List[str], delay: float = 1.0) -> Dict[str, Dict]:
        """
        Search multiple domains with rate limiting
        
        Args:
            domains: List of domains to search
            delay: Delay between requests in seconds
        
        Returns:
            Dictionary mapping domains to their results
        """
        results = {}
        
        for i, domain in enumerate(domains):
            logger.info(f"Searching domain {i+1}/{len(domains)}: {domain}")
            
            # Search domain
            result = self.search_domain(domain)
            results[domain] = result
            
            # Rate limiting
            if i < len(domains) - 1:
                time.sleep(delay)
        
        return results
    
    def test_connection(self) -> bool:
        """
        Test if the search API is accessible
        
        Returns:
            True if API is accessible, False otherwise
        """
        try:
            # Try a simple search
            params = self.default_params.copy()
            params['q'] = 'test'
            
            response = self.session.get(
                f"{self.base_url}?{urlencode(params)}", 
                timeout=10
            )
            
            return response.status_code == 200
            
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return False