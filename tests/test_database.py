"""
Unit tests for the database module (Phase 5).
Tests query history storage, retrieval, search, and statistics.
"""

import pytest
import os
import tempfile
from datetime import datetime
from src.core.database import QueryHistoryDB


class TestQueryHistoryDB:
    """Test suite for QueryHistoryDB class."""
    
    @pytest.fixture
    def temp_db(self):
        """Create a temporary database for testing."""
        # Create a temporary file
        fd, path = tempfile.mkstemp(suffix='.db')
        os.close(fd)
        
        # Create database instance
        db = QueryHistoryDB(db_path=path)
        
        yield db
        
        # Cleanup - close connection first
        db.close()
        
        # Then delete file
        if os.path.exists(path):
            try:
                os.unlink(path)
            except PermissionError:
                # On Windows, sometimes file is still locked
                import time
                time.sleep(0.1)
                os.unlink(path)
    
    def test_database_initialization(self, temp_db):
        """Test that database initializes correctly."""
        assert temp_db.db_path.endswith('.db')
        assert os.path.exists(temp_db.db_path)
    
    def test_save_query(self, temp_db):
        """Test saving a query to the database."""
        query = "What is machine learning?"
        state = {
            'analysis': 'Machine learning is...',
            'current_iteration': 3,
            'sources': [
                {'title': 'ML Guide', 'url': 'http://example.com/ml'},
                {'title': 'Deep Learning', 'url': 'http://example.com/dl'}
            ],
            'search_queries': ['machine learning', 'ML basics'],
            'iteration_analyses': ['Analysis 1', 'Analysis 2', 'Analysis 3']
        }
        model = 'gemini-2.5-flash'
        
        # Save query
        query_id = temp_db.save_query(query, state, model)
        
        assert query_id is not None
        assert query_id > 0
    
    def test_get_recent_queries(self, temp_db):
        """Test retrieving recent queries."""
        # Save multiple queries
        for i in range(5):
            query = f"Test query {i + 1}"
            state = {
                'analysis': f'Analysis {i + 1}',
                'current_iteration': i + 1,
                'sources': [],
                'search_queries': [query],
                'iteration_analyses': [f'Iteration analysis {i + 1}']
            }
            temp_db.save_query(query, state, 'gemini-2.5-flash')
        
        # Get recent queries
        recent = temp_db.get_recent_queries(limit=3)
        
        assert len(recent) == 3
        assert recent[0]['query'] == 'Test query 5'  # Most recent first
        assert recent[1]['query'] == 'Test query 4'
        assert recent[2]['query'] == 'Test query 3'
    
    def test_search_queries(self, temp_db):
        """Test searching queries by keyword."""
        # Save queries with different keywords
        queries = [
            ("What is Python programming?", "Python basics"),
            ("JavaScript tutorial", "JS tutorial"),
            ("Python vs JavaScript", "Comparison"),
        ]
        
        for query, analysis in queries:
            state = {
                'analysis': analysis,
                'current_iteration': 1,
                'sources': [],
                'search_queries': [query],
                'iteration_analyses': [analysis]
            }
            temp_db.save_query(query, state, 'gemini-2.5-flash')
        
        # Search for Python
        results = temp_db.search_queries('Python')
        assert len(results) == 2
        assert all('Python' in r['query'] or 'Python' in r['result'] for r in results)
        
        # Search for JavaScript
        results = temp_db.search_queries('JavaScript')
        assert len(results) == 2
    
    def test_delete_query(self, temp_db):
        """Test deleting a query."""
        # Save a query
        query = "Test query to delete"
        state = {
            'analysis': 'Test analysis',
            'current_iteration': 1,
            'sources': [],
            'search_queries': [query],
            'iteration_analyses': ['Test']
        }
        query_id = temp_db.save_query(query, state, 'gemini-2.5-flash')
        
        # Verify it exists
        recent = temp_db.get_recent_queries(limit=10)
        assert any(q['id'] == query_id for q in recent)
        
        # Delete it
        temp_db.delete_query(query_id)
        
        # Verify it's gone
        recent = temp_db.get_recent_queries(limit=10)
        assert not any(q['id'] == query_id for q in recent)
    
    def test_clear_all(self, temp_db):
        """Test clearing all queries."""
        # Save multiple queries
        for i in range(5):
            query = f"Query {i + 1}"
            state = {
                'analysis': f'Analysis {i + 1}',
                'current_iteration': 1,
                'sources': [],
                'search_queries': [query],
                'iteration_analyses': [f'Analysis {i + 1}']
            }
            temp_db.save_query(query, state, 'gemini-2.5-flash')
        
        # Verify queries exist
        recent = temp_db.get_recent_queries(limit=10)
        assert len(recent) == 5
        
        # Clear all
        temp_db.clear_all()
        
        # Verify all gone
        recent = temp_db.get_recent_queries(limit=10)
        assert len(recent) == 0
    
    def test_get_statistics(self, temp_db):
        """Test getting statistics."""
        # Save queries with varying iterations and sources
        queries_data = [
            (2, 5),  # 2 iterations, 5 sources
            (3, 8),  # 3 iterations, 8 sources
            (1, 3),  # 1 iteration, 3 sources
            (4, 10), # 4 iterations, 10 sources
        ]
        
        for iterations, source_count in queries_data:
            sources = [{'title': f'Source {i}', 'url': f'http://example.com/{i}'} 
                      for i in range(source_count)]
            state = {
                'analysis': 'Test',
                'current_iteration': iterations,
                'sources': sources,
                'search_queries': ['test'],
                'iteration_analyses': ['test'] * iterations
            }
            temp_db.save_query(f'Test query', state, 'gemini-2.5-flash')
        
        # Get statistics
        stats = temp_db.get_statistics()
        
        assert stats['total_queries'] == 4
        assert stats['avg_iterations'] == 2.5  # (2+3+1+4)/4 = 2.5
        assert stats['total_iterations'] == 10  # 2+3+1+4 = 10
        assert stats['avg_sources'] == 6.5  # (5+8+3+10)/4 = 6.5
    
    def test_empty_database_statistics(self, temp_db):
        """Test statistics on empty database."""
        stats = temp_db.get_statistics()
        
        assert stats['total_queries'] == 0
        assert stats['avg_iterations'] == 0
        assert stats['total_iterations'] == 0
        assert stats['avg_sources'] == 0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
