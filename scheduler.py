"""Task scheduler for WebSpy"""

import schedule
import time
import threading
import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict
import json

from config import Config
from database import Database
from search_client import SearchClient
from ollama_client import OllamaClient

logger = logging.getLogger(__name__)


class WebAnalyzer:
    """Core analyzer that combines search and summary generation"""
    
    def __init__(self):
        self.db = Database()
        self.search_client = SearchClient()
        self.ollama_client = OllamaClient()
    
    def analyze_website(self, website_id: int) -> bool:
        """
        Analyze a single website
        
        Args:
            website_id: ID of the website to analyze
        
        Returns:
            True if analysis successful, False otherwise
        """
        try:
            # Get website info
            website = self.db.get_website(website_id)
            if not website:
                logger.error(f"Website with ID {website_id} not found")
                return False
            
            domain = website['domain']
            logger.info(f"Starting analysis for {domain}")
            
            # Log start
            self.db.add_log(website_id, 'analysis_start', 'started', f'Analyzing {domain}')
            
            # Step 1: Search for domain
            search_results = self.search_client.search_domain(domain)
            
            if 'error' in search_results:
                self.db.add_log(website_id, 'search', 'failed', search_results['error'])
                return False
            
            # Save search results
            today = datetime.now().strftime('%Y-%m-%d')
            search_id = self.db.save_search_result(
                website_id,
                today,
                search_results['total_results'],
                search_results
            )
            
            self.db.add_log(
                website_id, 
                'search', 
                'success', 
                f"Found {search_results['total_results']} results"
            )
            
            # Step 2: Generate summary using Ollama
            summary_context = {
                'domain': domain,
                'date': today,
                'total_results': search_results['total_results']
            }
            
            # Prepare content for summary
            content = json.dumps(search_results, ensure_ascii=False, indent=2)
            
            summary = self.ollama_client.generate_summary(content, summary_context)
            
            if summary:
                # Save summary
                self.db.save_summary(
                    website_id,
                    today,
                    summary,
                    Config.OLLAMA_MODEL,
                    search_id
                )
                
                self.db.add_log(website_id, 'summary', 'success', 'Summary generated')
                logger.info(f"Analysis completed for {domain}")
                return True
            else:
                self.db.add_log(website_id, 'summary', 'failed', 'Failed to generate summary')
                logger.error(f"Failed to generate summary for {domain}")
                return False
                
        except Exception as e:
            logger.error(f"Error analyzing website {website_id}: {e}")
            self.db.add_log(website_id, 'analysis', 'error', str(e))
            return False
    
    def analyze_all_websites(self) -> Dict[str, int]:
        """
        Analyze all active websites
        
        Returns:
            Dictionary with success and failure counts
        """
        websites = self.db.list_websites(active_only=True)
        
        results = {
            'total': len(websites),
            'success': 0,
            'failed': 0
        }
        
        logger.info(f"Starting analysis for {len(websites)} websites")
        
        for website in websites:
            if self.analyze_website(website['id']):
                results['success'] += 1
            else:
                results['failed'] += 1
            
            # Small delay between websites to avoid rate limiting
            time.sleep(2)
        
        logger.info(f"Analysis completed: {results}")
        return results
    
    def get_website_trends(self, website_id: int, days: int = 7) -> Optional[str]:
        """
        Get trend analysis for a website
        
        Args:
            website_id: Website ID
            days: Number of days to analyze
        
        Returns:
            Trend analysis text
        """
        try:
            # Get historical data
            search_results = self.db.get_search_results(website_id, days)
            
            if len(search_results) < 2:
                return "Insufficient data for trend analysis"
            
            # Generate trend analysis
            trend_analysis = self.ollama_client.analyze_trends(search_results)
            
            return trend_analysis
            
        except Exception as e:
            logger.error(f"Error getting trends for website {website_id}: {e}")
            return None


class Scheduler:
    """Task scheduler for automated analysis"""
    
    def __init__(self):
        self.analyzer = WebAnalyzer()
        self.is_running = False
        self.thread = None
        self._setup_schedule()
    
    def _setup_schedule(self):
        """Setup scheduled tasks"""
        # Schedule daily analysis
        schedule_time = f"{Config.SCHEDULE_HOUR:02d}:{Config.SCHEDULE_MINUTE:02d}"
        schedule.every().day.at(schedule_time).do(self._run_daily_analysis)
        
        logger.info(f"Daily analysis scheduled at {schedule_time}")
    
    def _run_daily_analysis(self):
        """Run daily analysis task"""
        logger.info("Starting scheduled daily analysis")
        
        try:
            results = self.analyzer.analyze_all_websites()
            logger.info(f"Daily analysis completed: {results}")
            
        except Exception as e:
            logger.error(f"Error in daily analysis: {e}")
    
    def start(self):
        """Start the scheduler"""
        if self.is_running:
            logger.warning("Scheduler is already running")
            return
        
        self.is_running = True
        self.thread = threading.Thread(target=self._run_scheduler, daemon=True)
        self.thread.start()
        logger.info("Scheduler started")
    
    def stop(self):
        """Stop the scheduler"""
        self.is_running = False
        if self.thread:
            self.thread.join(timeout=5)
        logger.info("Scheduler stopped")
    
    def _run_scheduler(self):
        """Run the scheduler loop"""
        while self.is_running:
            schedule.run_pending()
            time.sleep(60)  # Check every minute
    
    def run_now(self, website_id: Optional[int] = None) -> Dict:
        """
        Run analysis immediately
        
        Args:
            website_id: Optional specific website to analyze
        
        Returns:
            Analysis results
        """
        try:
            if website_id:
                # Analyze specific website
                success = self.analyzer.analyze_website(website_id)
                return {
                    'success': success,
                    'website_id': website_id
                }
            else:
                # Analyze all websites
                return self.analyzer.analyze_all_websites()
                
        except Exception as e:
            logger.error(f"Error running immediate analysis: {e}")
            return {'error': str(e)}
    
    def get_next_run(self) -> Optional[str]:
        """
        Get the time of the next scheduled run
        
        Returns:
            Next run time as string
        """
        jobs = schedule.get_jobs()
        if jobs:
            next_run = min(job.next_run for job in jobs)
            return next_run.strftime('%Y-%m-%d %H:%M:%S')
        return None
    
    def get_status(self) -> Dict:
        """
        Get scheduler status
        
        Returns:
            Status dictionary
        """
        return {
            'is_running': self.is_running,
            'next_run': self.get_next_run(),
            'schedule_time': f"{Config.SCHEDULE_HOUR:02d}:{Config.SCHEDULE_MINUTE:02d}",
            'pending_jobs': len(schedule.get_jobs())
        }


# Global scheduler instance
scheduler_instance = None


def get_scheduler() -> Scheduler:
    """Get or create the global scheduler instance"""
    global scheduler_instance
    if scheduler_instance is None:
        scheduler_instance = Scheduler()
    return scheduler_instance


def run_analysis_task(website_id: Optional[int] = None) -> Dict:
    """
    Convenience function to run analysis
    
    Args:
        website_id: Optional website ID to analyze
    
    Returns:
        Analysis results
    """
    analyzer = WebAnalyzer()
    
    if website_id:
        success = analyzer.analyze_website(website_id)
        return {'success': success, 'website_id': website_id}
    else:
        return analyzer.analyze_all_websites()