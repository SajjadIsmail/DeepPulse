"""
Agent State Schema Definition
Defines the state structure that flows through the LangGraph workflow.
"""

from typing import TypedDict, List, Dict, Any, Optional
from datetime import datetime


class SearchResult(TypedDict):
    """Structure for individual search results."""
    title: str
    url: str
    content: str
    score: Optional[float]


class AgentState(TypedDict):
    """
    The state that flows through the agent workflow.
    Each node can read from and write to this state.
    """
    # Input
    query: str  # The user's research question
    
    # Search tracking
    search_queries: List[str]  # All search queries performed
    search_results: List[SearchResult]  # All accumulated search results
    
    # Analysis
    analysis: str  # The current comprehensive analysis
    iteration_analyses: List[str]  # Analyses from each iteration
    
    # Sources and citations
    sources: List[Dict[str, str]]  # Deduplicated sources with metadata
    
    # Control flow
    current_iteration: int  # Current iteration number
    max_iterations: int  # Maximum allowed iterations
    should_continue: bool  # Whether to continue researching
    
    # Metadata
    total_sources_found: int  # Total number of sources discovered
    started_at: Optional[str]  # Timestamp when research started
    completed_at: Optional[str]  # Timestamp when research completed
    
    # Phase 11: Fact extraction
    enable_extraction: bool  # Whether to enable deep fact extraction
    extractions: List[Dict[str, Any]]  # Extraction results per iteration
    aggregated_extraction: Optional[Dict[str, Any]]  # Aggregated extraction data
    extraction_error: Optional[str]  # Extraction error if any
    
    # Phase 12: Risk analysis
    enable_risk_analysis: bool  # Whether to enable risk pattern recognition
    risk_assessment: Optional[Dict[str, Any]]  # Risk assessment results
    risk_error: Optional[str]  # Risk analysis error if any
    
    # Phase 13: Connection mapping
    enable_connection_mapping: bool  # Whether to enable relationship graph building
    relationship_graph: Optional[Dict[str, Any]]  # Entity relationship graph
    connection_summary: Optional[Dict[str, Any]]  # Connection analysis summary
    connection_error: Optional[str]  # Connection mapping error if any
    
    # Phase 14: Enhanced source validation
    enable_source_validation: bool  # Whether to enable enhanced source validation
    source_credibility: Optional[Dict[str, Any]]  # Source credibility scores
    validation_results: Optional[List[Dict[str, Any]]]  # Fact validation results
    validation_error: Optional[str]  # Validation error if any
    
    # Error tracking
    errors: List[str]  # Any errors encountered during processing


def create_initial_state(query: str, max_iterations: int = 3, enable_extraction: bool = False, 
                        enable_risk_analysis: bool = False, enable_connection_mapping: bool = False,
                        enable_source_validation: bool = False) -> AgentState:
    """
    Create the initial state for a new research query.
    
    Args:
        query: The user's research question
        max_iterations: Maximum number of search-analysis iterations
        enable_extraction: Whether to enable deep fact extraction
        enable_risk_analysis: Whether to enable risk pattern recognition
        enable_connection_mapping: Whether to enable relationship graph building
        enable_source_validation: Whether to enable enhanced source validation
        
    Returns:
        AgentState: Initial state with default values
    """
    return AgentState(
        query=query,
        search_queries=[],
        search_results=[],
        analysis="",
        iteration_analyses=[],
        sources=[],
        current_iteration=0,
        max_iterations=max_iterations,
        should_continue=True,
        total_sources_found=0,
        started_at=datetime.utcnow().isoformat(),
        completed_at=None,
        enable_extraction=enable_extraction,
        extractions=[],
        aggregated_extraction=None,
        extraction_error=None,
        enable_risk_analysis=enable_risk_analysis,
        risk_assessment=None,
        risk_error=None,
        enable_connection_mapping=enable_connection_mapping,
        relationship_graph=None,
        connection_summary=None,
        connection_error=None,
        enable_source_validation=enable_source_validation,
        source_credibility=None,
        validation_results=None,
        validation_error=None,
        errors=[]
    )


def format_sources(sources: List[Dict[str, str]]) -> str:
    """
    Format sources into a readable citation list.
    
    Args:
        sources: List of source dictionaries
        
    Returns:
        str: Formatted sources as markdown
    """
    if not sources:
        return "No sources available."
    
    formatted = "## 📚 Sources\n\n"
    for idx, source in enumerate(sources, 1):
        title = source.get('title', 'Untitled')
        url = source.get('url', '#')
        formatted += f"{idx}. [{title}]({url})\n"
    
    return formatted


def add_search_result(state: AgentState, result: SearchResult) -> None:
    """
    Add a search result to the state (modifies in place).
    
    Args:
        state: Current agent state
        result: Search result to add
    """
    state['search_results'].append(result)
    state['total_sources_found'] += 1


def deduplicate_sources(sources: List[Dict[str, str]]) -> List[Dict[str, str]]:
    """
    Remove duplicate sources based on URL.
    
    Args:
        sources: List of sources that may contain duplicates
        
    Returns:
        List[Dict[str, str]]: Deduplicated sources
    """
    seen_urls = set()
    unique_sources = []
    
    for source in sources:
        url = source.get('url', '')
        if url and url not in seen_urls:
            seen_urls.add(url)
            unique_sources.append(source)
    
    return unique_sources
