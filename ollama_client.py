"""Ollama API client for WebSpy"""

import requests
import json
import logging
from typing import Dict, Optional, List
import time

from config import Config

logger = logging.getLogger(__name__)


class OllamaClient:
    """Client for Ollama API integration"""
    
    def __init__(self):
        self.base_url = Config.OLLAMA_API_URL
        self.model = Config.OLLAMA_MODEL
        self.timeout = Config.OLLAMA_TIMEOUT
        self.session = requests.Session()
    
    def generate_summary(self, content: str, context: Dict = None) -> Optional[str]:
        """
        Generate a summary using Ollama model
        
        Args:
            content: Content to summarize
            context: Additional context for the summary
        
        Returns:
            Generated summary text or None if failed
        """
        try:
            # Prepare the prompt
            prompt = self._build_summary_prompt(content, context)
            
            # Generate response
            logger.info(f"Generating summary with model: {self.model}")
            response = self._generate(prompt)
            
            if response:
                logger.info("Summary generated successfully")
                return response
            else:
                logger.warning("Failed to generate summary with Ollama, using fallback")
                return self._generate_fallback_summary(content, context)
                
        except Exception as e:
            logger.error(f"Error generating summary: {e}")
            return self._generate_fallback_summary(content, context)
    
    def _build_summary_prompt(self, content: str, context: Dict = None) -> str:
        """
        Build prompt for summary generation
        
        Args:
            content: Main content to summarize
            context: Additional context
        
        Returns:
            Formatted prompt string
        """
        prompt_parts = []
        
        # Add context if available
        if context:
            if 'domain' in context:
                prompt_parts.append(f"Website: {context['domain']}")
            if 'date' in context:
                prompt_parts.append(f"Analysis Date: {context['date']}")
            if 'total_results' in context:
                prompt_parts.append(f"Total Search Results: {context['total_results']}")
        
        # Main instruction
        prompt_parts.append("\n请详细分析并总结以下网站在最近一周的收录情况：")
        prompt_parts.append("\n分析要点：")
        prompt_parts.append("1. 收录数量趋势分析")
        prompt_parts.append("2. 主要内容类型分布")
        prompt_parts.append("3. 关键页面或内容识别")
        prompt_parts.append("4. SEO表现评估")
        prompt_parts.append("5. 改进建议")
        
        # Add content
        prompt_parts.append(f"\n搜索结果数据：\n{content}")
        
        # Request format
        prompt_parts.append("\n请用中文提供详细的分析报告，包括具体数据和可操作的建议。")
        
        return "\n".join(prompt_parts)
    
    def _generate_fallback_summary(self, content: str, context: Dict = None) -> str:
        """
        Generate a basic fallback summary when Ollama is unavailable
        
        Args:
            content: Content to summarize
            context: Additional context
        
        Returns:
            Basic summary string
        """
        try:
            # Parse the content if it's JSON
            import json
            try:
                data = json.loads(content)
            except:
                data = {"raw": content}
            
            # Build basic summary
            summary_parts = []
            
            if context:
                if 'domain' in context:
                    summary_parts.append(f"网站分析报告: {context['domain']}")
                if 'date' in context:
                    summary_parts.append(f"分析日期: {context['date']}")
                if 'total_results' in context:
                    summary_parts.append(f"搜索结果总数: {context['total_results']}")
            
            summary_parts.append("\n基础分析摘要:")
            summary_parts.append("- 数据收集成功完成")
            
            if isinstance(data, dict):
                if 'total_results' in data:
                    summary_parts.append(f"- 总共找到 {data['total_results']} 条相关结果")
                if 'results' in data and isinstance(data['results'], list):
                    summary_parts.append(f"- 详细记录数: {len(data['results'])}")
            
            summary_parts.append("\n注意: 这是一个基础摘要，详细的AI分析暂时不可用。")
            
            return "\n".join(summary_parts)
            
        except Exception as e:
            logger.error(f"Error generating fallback summary: {e}")
            return f"分析摘要生成失败: {str(e)}"
    
    def _generate(self, prompt: str, max_retries: int = 3) -> Optional[str]:
        """
        Generate text using Ollama API
        
        Args:
            prompt: Input prompt
            max_retries: Maximum retry attempts
        
        Returns:
            Generated text or None if failed
        """
        url = f"{self.base_url}/api/generate"
        
        for attempt in range(max_retries):
            try:
                # Prepare request data
                data = {
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.7,
                        "top_p": 0.9,
                        "max_tokens": 2000
                    }
                }
                
                # Make request with configurable timeout
                response = self.session.post(
                    url,
                    json=data,
                    timeout=self.timeout
                )
                response.raise_for_status()
                
                # Parse response
                result = response.json()
                
                if 'response' in result:
                    return result['response']
                elif 'text' in result:
                    return result['text']
                else:
                    logger.warning(f"Unexpected response format: {result}")
                    return None
                    
            except requests.exceptions.Timeout:
                logger.warning(f"Generation timeout on attempt {attempt + 1} after {self.timeout} seconds")
                if attempt < max_retries - 1:
                    logger.info(f"Retrying with longer delay...")
                    time.sleep(10)  # Increased delay between retries
                    
            except requests.exceptions.RequestException as e:
                logger.warning(f"Request failed on attempt {attempt + 1}: {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                    
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse response: {e}")
                return None
        
        logger.error("All generation attempts failed")
        return None
    
    def analyze_trends(self, historical_data: List[Dict]) -> Optional[str]:
        """
        Analyze trends from historical data
        
        Args:
            historical_data: List of historical search results
        
        Returns:
            Trend analysis text
        """
        try:
            # Prepare data for analysis
            prompt = self._build_trend_prompt(historical_data)
            
            # Generate analysis
            logger.info("Generating trend analysis")
            response = self._generate(prompt)
            
            return response
            
        except Exception as e:
            logger.error(f"Error analyzing trends: {e}")
            return None
    
    def _build_trend_prompt(self, historical_data: List[Dict]) -> str:
        """
        Build prompt for trend analysis
        
        Args:
            historical_data: Historical data points
        
        Returns:
            Formatted prompt
        """
        prompt_parts = []
        
        prompt_parts.append("分析以下网站收录数据的趋势：\n")
        
        # Format historical data
        for data in historical_data:
            date = data.get('search_date', 'Unknown')
            count = data.get('total_results', 0)
            prompt_parts.append(f"日期: {date}, 收录数: {count}")
        
        prompt_parts.append("\n请分析：")
        prompt_parts.append("1. 收录数量的变化趋势")
        prompt_parts.append("2. 可能的原因分析")
        prompt_parts.append("3. 未来趋势预测")
        prompt_parts.append("4. 优化建议")
        
        return "\n".join(prompt_parts)
    
    def compare_websites(self, websites_data: Dict[str, Dict]) -> Optional[str]:
        """
        Compare multiple websites
        
        Args:
            websites_data: Dictionary of website data
        
        Returns:
            Comparison analysis
        """
        try:
            # Build comparison prompt
            prompt = self._build_comparison_prompt(websites_data)
            
            # Generate comparison
            logger.info("Generating website comparison")
            response = self._generate(prompt)
            
            return response
            
        except Exception as e:
            logger.error(f"Error comparing websites: {e}")
            return None
    
    def _build_comparison_prompt(self, websites_data: Dict[str, Dict]) -> str:
        """
        Build prompt for website comparison
        
        Args:
            websites_data: Data for multiple websites
        
        Returns:
            Formatted prompt
        """
        prompt_parts = []
        
        prompt_parts.append("对比分析以下网站的表现：\n")
        
        for domain, data in websites_data.items():
            prompt_parts.append(f"\n网站: {domain}")
            prompt_parts.append(f"收录数: {data.get('total_results', 0)}")
            if 'summary' in data:
                prompt_parts.append(f"摘要: {data['summary'][:200]}...")
        
        prompt_parts.append("\n请提供：")
        prompt_parts.append("1. 各网站的优势和劣势")
        prompt_parts.append("2. 性能排名")
        prompt_parts.append("3. 最佳实践建议")
        prompt_parts.append("4. 改进重点")
        
        return "\n".join(prompt_parts)
    
    def test_connection(self) -> bool:
        """
        Test if Ollama API is accessible
        
        Returns:
            True if API is accessible, False otherwise
        """
        try:
            # Try to get model list
            url = f"{self.base_url}/api/tags"
            response = self.session.get(url, timeout=30)  # Increased timeout for connection test
            
            if response.status_code == 200:
                # Check if our model is available
                models = response.json().get('models', [])
                model_names = [m.get('name', '') for m in models]
                
                if self.model in model_names:
                    logger.info(f"Model {self.model} is available")
                    return True
                else:
                    logger.warning(f"Model {self.model} not found. Available models: {model_names}")
                    # Still return True if API is accessible
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"Ollama connection test failed: {e}")
            return False
    
    def get_model_info(self) -> Optional[Dict]:
        """
        Get information about the current model
        
        Returns:
            Model information dictionary
        """
        try:
            url = f"{self.base_url}/api/show"
            data = {"name": self.model}
            
            response = self.session.post(url, json=data, timeout=10)
            
            if response.status_code == 200:
                return response.json()
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to get model info: {e}")
            return None