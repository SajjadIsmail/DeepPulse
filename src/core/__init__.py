"""
Core Infrastructure Module
Contains fundamental components for the Deep Research Agent.
"""

from .state import AgentState, create_initial_state
from .database import QueryHistoryDB, get_db
from .cache import CacheClient, get_cache_client, get_cache_stats
from .utils import (
    validate_url,
    extract_domain,
    deduplicate_by_url,
    deduplicate_by_domain,
    format_source_list,
    truncate_text,
    extract_key_terms,
    format_markdown_sections,
    calculate_content_similarity,
    merge_sources,
)
from .monitoring import HealthChecker, get_health_checker

__all__ = [
    'AgentState',
    'create_initial_state',
    'QueryHistoryDB',
    'get_db',
    'CacheClient',
    'get_cache_client',
    'get_cache_stats',
    'validate_url',
    'extract_domain',
    'deduplicate_by_url',
    'deduplicate_by_domain',
    'format_source_list',
    'truncate_text',
    'extract_key_terms',
    'format_markdown_sections',
    'calculate_content_similarity',
    'merge_sources',
    'HealthChecker',
    'get_health_checker',
]
