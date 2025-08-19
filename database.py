"""Database models and operations for WebSpy"""

import sqlite3
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any
import json
import logging
from contextlib import contextmanager

from config import Config

logger = logging.getLogger(__name__)


class Database:
    """Database manager for WebSpy"""
    
    def __init__(self, db_path: str = None):
        self.db_path = db_path or Config.DATABASE_PATH
        self.init_db()
    
    @contextmanager
    def get_connection(self):
        """Context manager for database connections"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"Database error: {e}")
            raise
        finally:
            conn.close()
    
    def init_db(self):
        """Initialize database tables"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Websites table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS websites (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    domain TEXT UNIQUE NOT NULL,
                    name TEXT,
                    description TEXT,
                    is_active BOOLEAN DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Search results table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS search_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    website_id INTEGER NOT NULL,
                    search_date DATE NOT NULL,
                    total_results INTEGER DEFAULT 0,
                    raw_data TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (website_id) REFERENCES websites (id),
                    UNIQUE(website_id, search_date)
                )
            ''')
            
            # Summaries table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS summaries (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    website_id INTEGER NOT NULL,
                    summary_date DATE NOT NULL,
                    summary_text TEXT,
                    model_used TEXT,
                    search_result_id INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (website_id) REFERENCES websites (id),
                    FOREIGN KEY (search_result_id) REFERENCES search_results (id),
                    UNIQUE(website_id, summary_date)
                )
            ''')
            
            # Analysis logs table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS analysis_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    website_id INTEGER NOT NULL,
                    action TEXT NOT NULL,
                    status TEXT,
                    message TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (website_id) REFERENCES websites (id)
                )
            ''')
            
            # Create indexes
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_search_results_date ON search_results(search_date)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_summaries_date ON summaries(summary_date)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_logs_created ON analysis_logs(created_at)')
            
            logger.info("Database initialized successfully")
    
    # Website operations
    def add_website(self, domain: str, name: str = None, description: str = None) -> int:
        """Add a new website to monitor"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR IGNORE INTO websites (domain, name, description)
                VALUES (?, ?, ?)
            ''', (domain, name or domain, description))
            
            if cursor.lastrowid:
                logger.info(f"Added website: {domain}")
                return cursor.lastrowid
            else:
                cursor.execute('SELECT id FROM websites WHERE domain = ?', (domain,))
                return cursor.fetchone()['id']
    
    def get_website(self, website_id: int) -> Optional[Dict]:
        """Get website by ID"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM websites WHERE id = ?', (website_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def get_website_by_domain(self, domain: str) -> Optional[Dict]:
        """Get website by domain"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM websites WHERE domain = ?', (domain,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def list_websites(self, active_only: bool = True) -> List[Dict]:
        """List all websites"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            query = 'SELECT * FROM websites'
            if active_only:
                query += ' WHERE is_active = 1'
            query += ' ORDER BY created_at DESC'
            cursor.execute(query)
            return [dict(row) for row in cursor.fetchall()]
    
    def update_website(self, website_id: int, **kwargs) -> bool:
        """Update website information"""
        allowed_fields = ['name', 'description', 'is_active']
        updates = {k: v for k, v in kwargs.items() if k in allowed_fields}
        
        if not updates:
            return False
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            set_clause = ', '.join([f"{k} = ?" for k in updates.keys()])
            values = list(updates.values()) + [website_id]
            cursor.execute(f'''
                UPDATE websites 
                SET {set_clause}, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', values)
            return cursor.rowcount > 0
    
    def delete_website(self, website_id: int) -> bool:
        """Delete website and all related data"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM analysis_logs WHERE website_id = ?', (website_id,))
            cursor.execute('DELETE FROM summaries WHERE website_id = ?', (website_id,))
            cursor.execute('DELETE FROM search_results WHERE website_id = ?', (website_id,))
            cursor.execute('DELETE FROM websites WHERE id = ?', (website_id,))
            return cursor.rowcount > 0
    
    # Search results operations
    def save_search_result(self, website_id: int, search_date: str, 
                          total_results: int, raw_data: Dict) -> int:
        """Save search results"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO search_results 
                (website_id, search_date, total_results, raw_data)
                VALUES (?, ?, ?, ?)
            ''', (website_id, search_date, total_results, json.dumps(raw_data)))
            return cursor.lastrowid
    
    def get_search_results(self, website_id: int, days: int = 7) -> List[Dict]:
        """Get recent search results for a website"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
            cursor.execute('''
                SELECT * FROM search_results 
                WHERE website_id = ? AND search_date >= ?
                ORDER BY search_date DESC
            ''', (website_id, start_date))
            
            results = []
            for row in cursor.fetchall():
                result = dict(row)
                result['raw_data'] = json.loads(result['raw_data']) if result['raw_data'] else {}
                results.append(result)
            return results
    
    # Summary operations
    def save_summary(self, website_id: int, summary_date: str, 
                    summary_text: str, model_used: str, search_result_id: int = None) -> int:
        """Save analysis summary"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO summaries 
                (website_id, summary_date, summary_text, model_used, search_result_id)
                VALUES (?, ?, ?, ?, ?)
            ''', (website_id, summary_date, summary_text, model_used, search_result_id))
            return cursor.lastrowid
    
    def get_summaries(self, website_id: int, days: int = 30) -> List[Dict]:
        """Get recent summaries for a website"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
            cursor.execute('''
                SELECT * FROM summaries 
                WHERE website_id = ? AND summary_date >= ?
                ORDER BY summary_date DESC
            ''', (website_id, start_date))
            return [dict(row) for row in cursor.fetchall()]
    
    def get_latest_summary(self, website_id: int) -> Optional[Dict]:
        """Get the latest summary for a website"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM summaries 
                WHERE website_id = ?
                ORDER BY summary_date DESC
                LIMIT 1
            ''', (website_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    # Log operations
    def add_log(self, website_id: int, action: str, status: str, message: str = None):
        """Add analysis log entry"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO analysis_logs (website_id, action, status, message)
                VALUES (?, ?, ?, ?)
            ''', (website_id, action, status, message))
    
    def get_logs(self, website_id: int = None, limit: int = 100) -> List[Dict]:
        """Get analysis logs"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            if website_id:
                cursor.execute('''
                    SELECT l.*, w.domain 
                    FROM analysis_logs l
                    JOIN websites w ON l.website_id = w.id
                    WHERE l.website_id = ?
                    ORDER BY l.created_at DESC
                    LIMIT ?
                ''', (website_id, limit))
            else:
                cursor.execute('''
                    SELECT l.*, w.domain 
                    FROM analysis_logs l
                    JOIN websites w ON l.website_id = w.id
                    ORDER BY l.created_at DESC
                    LIMIT ?
                ''', (limit,))
            return [dict(row) for row in cursor.fetchall()]
    
    # Statistics
    def get_statistics(self) -> Dict[str, Any]:
        """Get overall statistics"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            stats = {}
            
            cursor.execute('SELECT COUNT(*) as total FROM websites WHERE is_active = 1')
            stats['active_websites'] = cursor.fetchone()['total']
            
            cursor.execute('SELECT COUNT(*) as total FROM search_results WHERE DATE(created_at) = DATE("now")')
            stats['searches_today'] = cursor.fetchone()['total']
            
            cursor.execute('SELECT COUNT(*) as total FROM summaries WHERE DATE(created_at) = DATE("now")')
            stats['summaries_today'] = cursor.fetchone()['total']
            
            cursor.execute('''
                SELECT COUNT(DISTINCT website_id) as total 
                FROM summaries 
                WHERE DATE(summary_date) >= DATE("now", "-7 days")
            ''')
            stats['websites_analyzed_week'] = cursor.fetchone()['total']
            
            return stats