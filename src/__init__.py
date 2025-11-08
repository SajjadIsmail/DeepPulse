"""
Source package initialization for the Deep Research AI Agent.
This package contains the core agent logic, nodes, and utilities.
"""

from src.agent import DeepResearchAgent, create_agent, research
from src.core.state import AgentState, create_initial_state
from src.core.state import format_sources

# Analysis module
from src.analysis import (
    DeepFactExtractor,
    EntityExtractor,
    RiskAnalyzer,
    ConnectionGraph
)

# Validation module
from src.validation import (
    EnhancedSourceValidator,
    SourceCredibilityScorer
)

__version__ = "0.1.0"

__all__ = [
    # Agent
    'DeepResearchAgent',
    'create_agent',
    'research',
    # Core
    'AgentState',
    'create_initial_state',
    'format_sources',
    # Analysis
    'DeepFactExtractor',
    'EntityExtractor',
    'RiskAnalyzer',
    'ConnectionGraph',
    # Validation
    'EnhancedSourceValidator',
    'SourceCredibilityScorer'
]

