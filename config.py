"""Configuration module for WebSpy"""

import os
from typing import Dict, Any

class Config:
    """Application configuration"""
    
    # Database
    DATABASE_PATH = os.getenv('DATABASE_PATH', 'webspy.db')
    
    # Search API
    SEARCH_API_URL = os.getenv('SEARCH_API_URL', 'https://ss2.upix.site/search')
    SEARCH_TIME_RANGE = os.getenv('SEARCH_TIME_RANGE', 'week')
    SEARCH_LANGUAGE = os.getenv('SEARCH_LANGUAGE', 'en')
    SEARCH_SAFESEARCH = os.getenv('SEARCH_SAFESEARCH', '0')
    SEARCH_CATEGORIES = os.getenv('SEARCH_CATEGORIES', 'general')
    
    # Ollama API
    OLLAMA_API_URL = os.getenv('OLLAMA_API_URL', 'http://65.21.230.250:11434')
    OLLAMA_MODEL = os.getenv('OLLAMA_MODEL', 'gemma3n:e4b')
    OLLAMA_TIMEOUT = int(os.getenv('OLLAMA_TIMEOUT', '60'))  # 60 seconds default timeout, can be overridden
    
    # Scheduler
    SCHEDULE_HOUR = int(os.getenv('SCHEDULE_HOUR', '2'))  # Daily run at 2 AM
    SCHEDULE_MINUTE = int(os.getenv('SCHEDULE_MINUTE', '0'))
    
    # Flask
    FLASK_HOST = os.getenv('FLASK_HOST', '0.0.0.0')
    FLASK_PORT = int(os.getenv('FLASK_PORT', '7890'))
    FLASK_DEBUG = os.getenv('FLASK_DEBUG', 'False').lower() == 'true'
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    
    # Logging
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE = os.getenv('LOG_FILE', 'webspy.log')
    
    @classmethod
    def get_config_dict(cls) -> Dict[str, Any]:
        """Get all configuration as dictionary"""
        return {
            key: getattr(cls, key)
            for key in dir(cls)
            if not key.startswith('_') and not callable(getattr(cls, key))
        }
    
    @classmethod
    def validate(cls):
        """Validate configuration"""
        if cls.SECRET_KEY == 'dev-secret-key-change-in-production':
            print("WARNING: Using default SECRET_KEY. Please set SECRET_KEY environment variable in production.")
        
        if not cls.OLLAMA_API_URL:
            raise ValueError("OLLAMA_API_URL is required")
        
        if not cls.SEARCH_API_URL:
            raise ValueError("SEARCH_API_URL is required")