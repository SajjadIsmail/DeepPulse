"""
Extraction Node
Performs deep fact extraction from search results.
Phase 11: Entity recognition, biographical data, and fact verification.
"""

from typing import Dict, Any
from src.core.state import AgentState
from src.analysis.extraction import DeepFactExtractor


class ExtractionNode:
    """Node responsible for extracting structured facts from search results."""
    
    def __init__(self):
        """Initialize the extraction node."""
        self.extractor = DeepFactExtractor()
        
        if self.extractor.is_available:
            print("✅ Extraction node: Initialized with spaCy NLP")
        else:
            print("⚠️  Extraction node: spaCy not available, extraction disabled")
    
    def __call__(self, state: AgentState) -> AgentState:
        """
        Execute fact extraction on search results.
        
        Args:
            state: Current agent state
            
        Returns:
            AgentState: Updated state with extracted facts
        """
        # Check if extraction is enabled
        if not state.get('enable_extraction', False):
            print("ℹ️  Fact extraction disabled (enable_extraction=False)")
            return state
        
        if not self.extractor.is_available:
            print("⚠️  Fact extraction unavailable (spaCy not installed)")
            state['extraction_error'] = "spaCy not available"
            return state
        
        try:
            print(f"\n=== Extraction Node (Iteration {state['current_iteration'] + 1}) ===")
            
            # Prepare sources for extraction
            search_results = state.get('search_results', [])
            
            if not search_results:
                print("No search results to extract from")
                return state
            
            # Convert search results to source format
            sources = []
            for result in search_results:
                sources.append({
                    'content': result.get('content', ''),
                    'url': result.get('url', ''),
                    'title': result.get('title', '')
                })
            
            print(f"Extracting facts from {len(sources)} sources...")
            
            # Perform extraction
            extraction_results = self.extractor.extract_from_sources(sources)
            
            # Store in state
            if 'extractions' not in state:
                state['extractions'] = []
            
            state['extractions'].append(extraction_results)
            
            # Update summary statistics
            entity_count = extraction_results.get('entities', {}).get('total_count', 0)
            people_count = len(extraction_results.get('entities', {}).get('people', []))
            orgs_count = len(extraction_results.get('entities', {}).get('organizations', []))
            financial_count = len(extraction_results.get('financial_connections', []))
            
            print(f"Extracted: {entity_count} entities "
                  f"({people_count} people, {orgs_count} organizations)")
            print(f"Found: {financial_count} financial connections")
            
            # Store aggregated extraction data
            if 'aggregated_extraction' not in state:
                state['aggregated_extraction'] = extraction_results
            else:
                # Merge with previous extractions
                state['aggregated_extraction'] = self._merge_extractions(
                    state['aggregated_extraction'],
                    extraction_results
                )
            
            print("=== Extraction Complete ===\n")
            
            return state
            
        except Exception as e:
            error_msg = f"Extraction error: {str(e)}"
            state['errors'].append(error_msg)
            print(error_msg)
            import traceback
            traceback.print_exc()
            return state
    
    def _merge_extractions(self, existing: Dict[str, Any], 
                          new: Dict[str, Any]) -> Dict[str, Any]:
        """
        Merge two extraction results.
        
        Args:
            existing: Existing extraction data
            new: New extraction data
            
        Returns:
            Merged extraction data
        """
        merged = {
            'total_sources': existing.get('total_sources', 0) + new.get('total_sources', 0),
            'entities': {
                'all': [],
                'people': [],
                'organizations': [],
                'locations': [],
                'dates': []
            },
            'biographical': existing.get('biographical', []),
            'financial_connections': existing.get('financial_connections', [])
        }
        
        # Merge entities
        for key in ['all', 'people', 'organizations', 'locations', 'dates']:
            merged['entities'][key] = (
                existing.get('entities', {}).get(key, []) +
                new.get('entities', {}).get(key, [])
            )
        
        # Deduplicate
        for key in ['all', 'people', 'organizations', 'locations', 'dates']:
            merged['entities'][key] = self._deduplicate(merged['entities'][key])
        
        merged['entities']['total_count'] = len(merged['entities']['all'])
        
        # Merge biographical data
        new_bio = new.get('biographical', [])
        merged['biographical'].extend(new_bio)
        
        # Merge financial connections
        new_financial = new.get('financial_connections', [])
        merged['financial_connections'].extend(new_financial)
        
        return merged
    
    def _deduplicate(self, items: list) -> list:
        """Remove duplicates from list of dicts based on text and label."""
        seen = set()
        unique = []
        
        for item in items:
            if isinstance(item, dict):
                key = (item.get('text', '').lower(), item.get('label', ''))
                if key not in seen:
                    seen.add(key)
                    unique.append(item)
            else:
                unique.append(item)
        
        return unique


# Convenience function for LangGraph integration
def extraction_node(state: AgentState) -> AgentState:
    """
    Extraction node function for LangGraph integration.
    
    Args:
        state: Current agent state
        
    Returns:
        AgentState: Updated state
    """
    node = ExtractionNode()
    return node(state)
