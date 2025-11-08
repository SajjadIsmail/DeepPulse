"""
Database module for persistent query history storage.
Uses SQLite for lightweight, serverless storage.
"""

import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class QueryHistoryDB:
    """Manages persistent storage of query history in SQLite."""
    
    def __init__(self, db_path: str = "data/query_history.db"):
        """
        Initialize the database connection.
        
        Args:
            db_path: Path to the SQLite database file
        """
        # Create data directory if it doesn't exist
        db_file = Path(db_path)
        db_file.parent.mkdir(parents=True, exist_ok=True)
        
        self.db_path = db_path
        self.conn = None
        self._create_tables()
    
    def _get_connection(self) -> sqlite3.Connection:
        """Get or create database connection."""
        if self.conn is None:
            self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
            self.conn.row_factory = sqlite3.Row  # Return rows as dictionaries
        return self.conn
    
    def _create_tables(self):
        """Create necessary database tables if they don't exist."""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # Create queries table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS queries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                query TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                iterations INTEGER,
                sources_count INTEGER,
                model TEXT,
                model_provider TEXT DEFAULT 'gemini',
                analysis TEXT,
                sources TEXT,
                metadata TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Add model_provider column if it doesn't exist (for existing databases)
        try:
            cursor.execute('ALTER TABLE queries ADD COLUMN model_provider TEXT DEFAULT "gemini"')
            logger.info("Added model_provider column to queries table")
        except sqlite3.OperationalError:
            # Column already exists
            pass
        
        conn.commit()
        logger.info(f"Database initialized at {self.db_path}")
    
    def save_query(self, query: str, final_state: Dict, model: str = "gemini-2.5-flash", 
                   model_provider: str = "gemini") -> int:
        """
        Save a query and its results to the database.
        
        Args:
            query: The research query
            final_state: The final agent state with results
            model: The AI model used
            model_provider: The AI provider (gemini, perplexity, etc.)
            
        Returns:
            int: The ID of the saved query
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # Extract data from final_state
        iterations = final_state.get('current_iteration', 0)
        sources_count = len(final_state.get('sources', []))
        analysis = final_state.get('analysis', '')
        sources = json.dumps(final_state.get('sources', []))
        
        # Save metadata
        metadata = {
            'search_queries': final_state.get('search_queries', []),
            'total_sources_found': final_state.get('total_sources_found', 0),
            'iteration_analyses': final_state.get('iteration_analyses', []),
            'started_at': final_state.get('started_at'),
            'completed_at': final_state.get('completed_at')
        }
        metadata_json = json.dumps(metadata)
        
        cursor.execute('''
            INSERT INTO queries (query, timestamp, iterations, sources_count, model, model_provider, analysis, sources, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (query, timestamp, iterations, sources_count, model, model_provider, analysis, sources, metadata_json))
        
        conn.commit()
        query_id = cursor.lastrowid
        
        logger.info(f"Saved query to database with ID: {query_id}")
        return query_id
    
    def get_recent_queries(self, limit: int = 10) -> List[Dict]:
        """
        Get recent queries from the database.
        
        Args:
            limit: Maximum number of queries to return
            
        Returns:
            List of query dictionaries
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, query, timestamp, iterations, sources_count, model, created_at
            FROM queries
            ORDER BY id DESC
            LIMIT ?
        ''', (limit,))
        
        rows = cursor.fetchall()
        
        queries = []
        for row in rows:
            queries.append({
                'id': row['id'],
                'query': row['query'],
                'timestamp': row['timestamp'],
                'iterations': row['iterations'],
                'sources_count': row['sources_count'],
                'model': row['model'],
                'created_at': row['created_at']
            })
        
        return queries
    
    def get_query_by_id(self, query_id: int) -> Optional[Dict]:
        """
        Get a specific query by ID with full details.
        
        Args:
            query_id: The query ID
            
        Returns:
            Full query dictionary or None if not found
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM queries WHERE id = ?
        ''', (query_id,))
        
        row = cursor.fetchone()
        
        if row is None:
            return None
        
        # Parse JSON fields
        sources = json.loads(row['sources']) if row['sources'] else []
        metadata = json.loads(row['metadata']) if row['metadata'] else {}
        
        return {
            'id': row['id'],
            'query': row['query'],
            'timestamp': row['timestamp'],
            'iterations': row['iterations'],
            'sources_count': row['sources_count'],
            'model': row['model'],
            'analysis': row['analysis'],
            'sources': sources,
            'metadata': metadata,
            'created_at': row['created_at']
        }
    
    def search_queries(self, search_term: str, limit: int = 10) -> List[Dict]:
        """
        Search queries by keyword.
        
        Args:
            search_term: The term to search for
            limit: Maximum number of results
            
        Returns:
            List of matching query dictionaries
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, query, timestamp, iterations, sources_count, model, created_at
            FROM queries
            WHERE query LIKE ?
            ORDER BY created_at DESC
            LIMIT ?
        ''', (f'%{search_term}%', limit))
        
        rows = cursor.fetchall()
        
        queries = []
        for row in rows:
            queries.append({
                'id': row['id'],
                'query': row['query'],
                'timestamp': row['timestamp'],
                'iterations': row['iterations'],
                'sources_count': row['sources_count'],
                'model': row['model'],
                'created_at': row['created_at']
            })
        
        return queries
    
    def delete_query(self, query_id: int) -> bool:
        """
        Delete a query by ID.
        
        Args:
            query_id: The query ID to delete
            
        Returns:
            bool: True if deleted, False if not found
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('DELETE FROM queries WHERE id = ?', (query_id,))
        conn.commit()
        
        deleted = cursor.rowcount > 0
        if deleted:
            logger.info(f"Deleted query ID: {query_id}")
        
        return deleted
    
    def clear_all(self) -> int:
        """
        Clear all queries from the database.
        
        Returns:
            int: Number of queries deleted
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) FROM queries')
        count = cursor.fetchone()[0]
        
        cursor.execute('DELETE FROM queries')
        conn.commit()
        
        logger.info(f"Cleared {count} queries from database")
        return count
    
    def get_statistics(self) -> Dict:
        """
        Get statistics about query history.
        
        Returns:
            Dictionary with statistics
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT 
                COUNT(*) as total_queries,
                AVG(iterations) as avg_iterations,
                AVG(sources_count) as avg_sources,
                SUM(iterations) as total_iterations
            FROM queries
        ''')
        
        row = cursor.fetchone()
        
        return {
            'total_queries': row['total_queries'] or 0,
            'avg_iterations': round(row['avg_iterations'] or 0, 2),
            'avg_sources': round(row['avg_sources'] or 0, 2),
            'total_iterations': row['total_iterations'] or 0
        }
    
    def close(self):
        """Close the database connection."""
        if self.conn:
            self.conn.close()
            self.conn = None
            logger.info("Database connection closed")


# Global instance
_db_instance = None


def get_db() -> QueryHistoryDB:
    """Get or create global database instance."""
    global _db_instance
    if _db_instance is None:
        _db_instance = QueryHistoryDB()
    return _db_instance
