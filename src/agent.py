"""
Deep Research Agent
Main agent implementation using LangGraph for orchestrating the research workflow.
Supports multi-model AI integration with configurable provider selection.
Phase 10: Enhanced with dynamic query refinement based on gap analysis.
Phase 11: Optional deep fact extraction with entity recognition.
Phase 12: Optional risk pattern recognition and red flag detection.
Phase 13: Optional connection mapping and relationship graph building.
Phase 14: Optional enhanced source validation with credibility scoring.
"""

from typing import Dict, Any, AsyncIterator, Optional
from langgraph.graph import StateGraph, END
from src.core.state import AgentState, create_initial_state
from src.nodes.search_node import WebSearchNode
from src.nodes.analysis_node import AnalysisNode
from src.nodes.decision_node import decision_node, should_continue
from src.nodes.extraction_node import ExtractionNode
from src.nodes.risk_node import RiskAssessmentNode
from src.nodes.connection_node import ConnectionMappingNode
from src.nodes.source_validation_node import SourceValidationNode


class DeepResearchAgent:
    """
    Deep Research Agent that performs multi-iteration web research.
    
    Uses LangGraph to orchestrate:
    1. Web search (Tavily) with AI-driven query refinement
    2. Fact extraction (Optional - spaCy NER)
    3. Connection mapping (Optional - relationship graphs)
    4. Risk assessment (Optional - red flag detection)
    5. Analysis (Gemini or Perplexity)
    6. Decision making (iteration control)
    """
    
    def __init__(self, provider: Optional[str] = None, enable_extraction: bool = False, 
                 enable_risk_analysis: bool = False, enable_connection_mapping: bool = False,
                 enable_source_validation: bool = False):
        """
        Initialize the research agent with LangGraph workflow.
        
        Args:
            provider: AI provider to use ("gemini" or "perplexity"). If None, uses config default.
            enable_extraction: Whether to enable deep fact extraction
            enable_risk_analysis: Whether to enable risk pattern recognition
            enable_connection_mapping: Whether to enable relationship graph building
            enable_source_validation: Whether to enable enhanced source validation
        """
        self.provider = provider
        self.enable_extraction = enable_extraction
        self.enable_risk_analysis = enable_risk_analysis
        self.enable_connection_mapping = enable_connection_mapping
        self.enable_source_validation = enable_source_validation
        self.search_node_instance = WebSearchNode(provider=provider)
        self.extraction_node_instance = ExtractionNode() if enable_extraction else None
        self.connection_node_instance = ConnectionMappingNode() if enable_connection_mapping else None
        self.validation_node_instance = SourceValidationNode() if enable_source_validation else None
        self.risk_node_instance = RiskAssessmentNode() if enable_risk_analysis else None
        self.analysis_node_instance = AnalysisNode(provider=provider)
        self.graph = self._build_graph()
        self.app = self.graph.compile()
    
    def _build_graph(self) -> StateGraph:
        """
        Build the LangGraph workflow.
        
        Returns:
            StateGraph: Compiled graph ready for execution
        """
        # Create the graph
        workflow = StateGraph(AgentState)
        
        # Add nodes
        workflow.add_node("search", self.search_node_instance)
        
        if self.enable_source_validation and self.validation_node_instance:
            workflow.add_node("validate_sources", self.validation_node_instance)
        
        if self.enable_extraction and self.extraction_node_instance:
            workflow.add_node("extract", self.extraction_node_instance)
        
        if self.enable_connection_mapping and self.connection_node_instance:
            workflow.add_node("map_connections", self.connection_node_instance)
        
        if self.enable_risk_analysis and self.risk_node_instance:
            workflow.add_node("risk_assess", self.risk_node_instance)
        
        workflow.add_node("analyze", self.analysis_node_instance)
        workflow.add_node("decide", decision_node)
        
        # Set entry point
        workflow.set_entry_point("search")
        
        # Add edges based on enabled features
        # Flow: search → validate_sources → extract → map_connections → risk_assess → analyze → decide
        
        # After search, check for source validation
        if self.enable_source_validation and self.validation_node_instance:
            # search -> validate_sources
            workflow.add_edge("search", "validate_sources")
            
            # After validation, check for extraction
            if self.enable_extraction and self.extraction_node_instance:
                # validate_sources -> extract
                workflow.add_edge("validate_sources", "extract")
                
                # After extraction, check for connection mapping
                if self.enable_connection_mapping and self.connection_node_instance:
                    # extract -> map_connections
                    workflow.add_edge("extract", "map_connections")
                    
                    # After connection mapping, check for risk analysis
                    if self.enable_risk_analysis and self.risk_node_instance:
                        # map_connections -> risk_assess -> analyze
                        workflow.add_edge("map_connections", "risk_assess")
                        workflow.add_edge("risk_assess", "analyze")
                    else:
                        # map_connections -> analyze (no risk)
                        workflow.add_edge("map_connections", "analyze")
                else:
                    # No connection mapping, check for risk analysis
                    if self.enable_risk_analysis and self.risk_node_instance:
                        # extract -> risk_assess -> analyze
                        workflow.add_edge("extract", "risk_assess")
                        workflow.add_edge("risk_assess", "analyze")
                    else:
                        # extract -> analyze (no connection, no risk)
                        workflow.add_edge("extract", "analyze")
            else:
                # No extraction after validation -> analyze
                workflow.add_edge("validate_sources", "analyze")
                
        elif self.enable_extraction and self.extraction_node_instance:
            # No validation, but has extraction
            # search -> extract
            workflow.add_edge("search", "extract")
            
            # After extraction, check for connection mapping
            if self.enable_connection_mapping and self.connection_node_instance:
                # extract -> map_connections
                workflow.add_edge("extract", "map_connections")
                
                # After connection mapping, check for risk analysis
                if self.enable_risk_analysis and self.risk_node_instance:
                    # map_connections -> risk_assess -> analyze
                    workflow.add_edge("map_connections", "risk_assess")
                    workflow.add_edge("risk_assess", "analyze")
                else:
                    # map_connections -> analyze (no risk)
                    workflow.add_edge("map_connections", "analyze")
            else:
                # No connection mapping, check for risk analysis
                if self.enable_risk_analysis and self.risk_node_instance:
                    # extract -> risk_assess -> analyze
                    workflow.add_edge("extract", "risk_assess")
                    workflow.add_edge("risk_assess", "analyze")
                else:
                    # extract -> analyze (no connection, no risk)
                    workflow.add_edge("extract", "analyze")
        else:
            # No validation, no extraction - direct to analyze
            workflow.add_edge("search", "analyze")
        
        # analyze -> decide
        workflow.add_edge("analyze", "decide")
        
        # decide -> (continue to search) OR (end)
        workflow.add_conditional_edges(
            "decide",
            should_continue,
            {
                "continue": "search",  # Loop back to search
                "end": END            # End the workflow
            }
        )
        
        return workflow
    
    def research(self, query: str, max_iterations: int = 3, enable_extraction: bool = None, 
                enable_risk_analysis: bool = None, enable_connection_mapping: bool = None,
                enable_source_validation: bool = None) -> Dict[str, Any]:
        """
        Perform research on a query.
        
        Args:
            query: The research question
            max_iterations: Maximum number of search-analysis iterations
            enable_extraction: Override instance setting for fact extraction
            enable_risk_analysis: Override instance setting for risk analysis
            enable_connection_mapping: Override instance setting for connection mapping
            enable_source_validation: Override instance setting for source validation
            
        Returns:
            Dict: Final state with analysis and sources
        """
        # Use parameter if provided, otherwise use instance setting
        extraction_enabled = enable_extraction if enable_extraction is not None else self.enable_extraction
        risk_enabled = enable_risk_analysis if enable_risk_analysis is not None else self.enable_risk_analysis
        connection_enabled = enable_connection_mapping if enable_connection_mapping is not None else self.enable_connection_mapping
        validation_enabled = enable_source_validation if enable_source_validation is not None else self.enable_source_validation
        
        # Create initial state
        initial_state = create_initial_state(
            query, max_iterations, extraction_enabled, risk_enabled,
            connection_enabled, validation_enabled
        )
        
        print(f"\n{'='*60}")
        print(f"🚀 Starting Research Agent")
        print(f"Query: {query}")
        print(f"Max Iterations: {max_iterations}")
        if extraction_enabled:
            print(f"Fact Extraction: ENABLED")
        if connection_enabled:
            print(f"Connection Mapping: ENABLED")
        if risk_enabled:
            print(f"Risk Analysis: ENABLED")
        if validation_enabled:
            print(f"Source Validation: ENABLED")
        print(f"{'='*60}\n")
        
        # Run the workflow
        final_state = self.app.invoke(initial_state)
        
        print(f"\n{'='*60}")
        print(f"🏁 Research Complete")
        print(f"Final iteration: {final_state.get('current_iteration', 0)}")
        print(f"Total sources: {len(final_state.get('sources', []))}")
        
        if validation_enabled:
            credibility = final_state.get('source_credibility', {})
            if credibility:
                tier_counts = {}
                for source_data in credibility.values():
                    tier = source_data.get('credibility_tier', 3)
                    tier_counts[tier] = tier_counts.get(tier, 0) + 1
                
                print(f"Source Credibility: {len(credibility)} sources validated")
                print(f"  Tier 1 (Academic/Gov): {tier_counts.get(1, 0)}")
                print(f"  Tier 2 (Major News): {tier_counts.get(2, 0)}")
                print(f"  Tier 3 (Tech/Industry): {tier_counts.get(3, 0)}")
                print(f"  Tier 4 (Wikipedia): {tier_counts.get(4, 0)}")
                print(f"  Tier 5 (Social Media): {tier_counts.get(5, 0)}")
                
            validation_results = final_state.get('validation_results', [])
            if validation_results:
                validated_count = sum(1 for r in validation_results if r.get('is_validated'))
                print(f"Fact Validation: {validated_count}/{len(validation_results)} facts validated")
        
        if extraction_enabled:
            entities = final_state.get('aggregated_extraction', {}).get('entities', {})
            print(f"Entities extracted: {entities.get('total_count', 0)}")
        
        if connection_enabled:
            graph_data = final_state.get('relationship_graph', {})
            if graph_data:
                stats = graph_data.get('statistics', {})
                print(f"Relationship Graph: {stats.get('total_entities', 0)} entities, "
                     f"{stats.get('total_relationships', 0)} connections")
        
        if risk_enabled:
            risk_assessment = final_state.get('risk_assessment', {})
            if risk_assessment:
                print(f"Risk Level: {risk_assessment.get('overall_risk_level', 'unknown').upper()}")
                print(f"Red Flags: {risk_assessment.get('red_flags_count', 0)}")
        
        print(f"Analysis length: {len(final_state.get('analysis', ''))}")
        print(f"{'='*60}\n")
        
        return final_state
    
    async def research_stream(
        self, 
        query: str, 
        max_iterations: int = 3
    ) -> AsyncIterator[Dict[str, Any]]:
        """
        Perform research with streaming updates.
        
        Args:
            query: The research question
            max_iterations: Maximum number of search-analysis iterations
            
        Yields:
            Dict: State updates at each step
        """
        # Create initial state
        initial_state = create_initial_state(query, max_iterations)
        
        # Stream the workflow
        async for event in self.app.astream(initial_state):
            yield event
    
    def get_workflow_diagram(self) -> str:
        """
        Get a text representation of the workflow.
        
        Returns:
            str: Workflow diagram
        """
        if self.enable_extraction and self.enable_risk_analysis and self.enable_connection_mapping and self.enable_source_validation:
            return """
            Deep Research Agent Workflow (Full Analysis Mode + All Features)
            ================================================================
            
            START
              ↓
            [SEARCH]  ← Loop back with AI-refined query if gaps detected
              ↓
            [VALIDATE SOURCES] (Phase 14: Credibility Scoring & Fact Validation)
              ↓
            [EXTRACT] (Phase 11: Entity Recognition & Fact Verification)
              ↓
            [MAP CONNECTIONS] (Phase 13: Relationship Graph Building)
              ↓
            [RISK ASSESS] (Phase 12: Red Flag Detection & Risk Scoring)
              ↓
            [ANALYZE]
              ↓
            [DECIDE]
              ↓
            END (if complete or max iterations)
            
            Nodes:
            - SEARCH: Web search using Tavily API with dynamic query refinement
              * Iteration 1: Original query
              * Iteration 2+: AI analyzes gaps and generates targeted queries
            - VALIDATE SOURCES: Enhanced source validation (Phase 14)
              * Domain credibility scoring (5-tier system: Academic/Gov, Major News, Tech, Wiki, Social)
              * Semantic similarity matching for fact cross-referencing
              * Citation quality assessment
              * Primary source detection
            - EXTRACT: Deep fact extraction (Phase 11)
              * Entity recognition (people, organizations, locations, dates)
              * Biographical data extraction
              * Financial connections mapping
              * Fact verification across sources
            - MAP CONNECTIONS: Knowledge graph construction (Phase 13)
              * Build entity relationship graphs
              * Multi-hop path finding (BFS/DFS)
              * Connection analysis (key entities, clusters, isolated nodes)
              * 13 relationship types (WORKS_AT, FOUNDED, INVESTED_IN, etc.)
            - RISK ASSESS: Risk pattern recognition (Phase 12)
              * Conflict detection between sources
              * Timeline inconsistency analysis
              * Red flag detection (fraud, scandals, legal issues)
              * Financial irregularity flagging
              * Risk scoring (0-100) with severity levels
            - ANALYZE: Synthesis using Google Gemini or Perplexity
              * Identifies missing information and knowledge gaps
            - DECIDE: Evaluate completeness and decide next action
            """
        elif self.enable_extraction and self.enable_risk_analysis and self.enable_connection_mapping:
            return """
            Deep Research Agent Workflow (Full Analysis Mode + Connection Mapping)
            ======================================================================
            
            START
              ↓
            [SEARCH]  ← Loop back with AI-refined query if gaps detected
              ↓
            [EXTRACT] (Phase 11: Entity Recognition & Fact Verification)
              ↓
            [MAP CONNECTIONS] (Phase 13: Relationship Graph Building)
              ↓
            [RISK ASSESS] (Phase 12: Red Flag Detection & Risk Scoring)
              ↓
            [ANALYZE]
              ↓
            [DECIDE]
              ↓
            END (if complete or max iterations)
            
            Nodes:
            - SEARCH: Web search using Tavily API with dynamic query refinement
              * Iteration 1: Original query
              * Iteration 2+: AI analyzes gaps and generates targeted queries
            - EXTRACT: Deep fact extraction (Phase 11)
              * Entity recognition (people, organizations, locations, dates)
              * Biographical data extraction
              * Financial connections mapping
              * Fact verification across sources
            - MAP CONNECTIONS: Knowledge graph construction (Phase 13)
              * Build entity relationship graphs
              * Multi-hop path finding (BFS/DFS)
              * Connection analysis (key entities, clusters, isolated nodes)
              * 13 relationship types (WORKS_AT, FOUNDED, INVESTED_IN, etc.)
            - RISK ASSESS: Risk pattern recognition (Phase 12)
              * Conflict detection between sources
              * Timeline inconsistency analysis
              * Red flag detection (fraud, scandals, legal issues)
              * Financial irregularity flagging
              * Risk scoring (0-100) with severity levels
            - ANALYZE: Synthesis using Google Gemini or Perplexity
              * Identifies missing information and knowledge gaps
            - DECIDE: Evaluate completeness and decide next action
            """
        elif self.enable_extraction and self.enable_risk_analysis:
            return """
            Deep Research Agent Workflow (Full Analysis Mode)
            ==================================================
            
            START
              ↓
            [SEARCH]  ← Loop back with AI-refined query if gaps detected
              ↓
            [EXTRACT] (Phase 11: Entity Recognition & Fact Verification)
              ↓
            [RISK ASSESS] (Phase 12: Red Flag Detection & Risk Scoring)
              ↓
            [ANALYZE]
              ↓
            [DECIDE]
              ↓
            END (if complete or max iterations)
            
            Nodes:
            - SEARCH: Web search using Tavily API with dynamic query refinement
              * Iteration 1: Original query
              * Iteration 2+: AI analyzes gaps and generates targeted queries
            - EXTRACT: Deep fact extraction (Phase 11)
              * Entity recognition (people, organizations, locations, dates)
              * Biographical data extraction
              * Financial connections mapping
              * Fact verification across sources
            - RISK ASSESS: Risk pattern recognition (Phase 12)
              * Conflict detection between sources
              * Timeline inconsistency analysis
              * Red flag detection (fraud, scandals, legal issues)
              * Financial irregularity flagging
              * Risk scoring (0-100) with severity levels
            - ANALYZE: Synthesis using Google Gemini or Perplexity
              * Identifies missing information and knowledge gaps
            - DECIDE: Evaluate completeness and decide next action
            """
        elif self.enable_extraction and self.enable_connection_mapping:
            return """
            Deep Research Agent Workflow (with Extraction + Connection Mapping)
            ===================================================================
            
            START
              ↓
            [SEARCH]  ← Loop back with AI-refined query if gaps detected
              ↓
            [EXTRACT] (Phase 11: Entity Recognition & Fact Verification)
              ↓
            [MAP CONNECTIONS] (Phase 13: Relationship Graph Building)
              ↓
            [ANALYZE]
              ↓
            [DECIDE]
              ↓
            END (if complete or max iterations)
            
            Nodes:
            - SEARCH: Web search using Tavily API
            - EXTRACT: Entity recognition and fact verification (Phase 11)
            - MAP CONNECTIONS: Knowledge graph construction with multi-hop path finding (Phase 13)
            - ANALYZE: Synthesis and gap identification
            - DECIDE: Evaluate completeness
            """
        elif self.enable_extraction:
            return """
            Deep Research Agent Workflow (with Fact Extraction)
            ===================================================
            
            START
              ↓
            [SEARCH]  ← Loop back with AI-refined query if gaps detected
              ↓
            [EXTRACT] (Phase 11: Entity Recognition & Fact Verification)
              ↓
            [ANALYZE]
              ↓
            [DECIDE]
              ↓
            END (if complete or max iterations)
            
            Nodes:
            - SEARCH: Web search using Tavily API with dynamic query refinement
              * Iteration 1: Original query
              * Iteration 2+: AI analyzes gaps and generates targeted queries
            - EXTRACT: Deep fact extraction (optional)
              * Entity recognition (people, organizations, locations, dates)
              * Biographical data extraction
              * Financial connections mapping
              * Fact verification across sources
            - ANALYZE: Synthesis using Google Gemini or Perplexity
              * Identifies missing information and knowledge gaps
            - DECIDE: Evaluate completeness and decide next action
            """
        else:
            return """
            Deep Research Agent Workflow
            ============================
            
            START
              ↓
            [SEARCH]  ← Loop back with AI-refined query if gaps detected
              ↓
            [ANALYZE]
              ↓
            [DECIDE]
              ↓
            END (if complete or max iterations)
            
            Nodes:
            - SEARCH: Web search using Tavily API with dynamic query refinement
              * Iteration 1: Original query
              * Iteration 2+: AI analyzes gaps and generates targeted queries
            - ANALYZE: Synthesis using Google Gemini or Perplexity
              * Identifies missing information and knowledge gaps
            - DECIDE: Evaluate completeness and decide next action
            """


def create_agent(provider: Optional[str] = None, enable_extraction: bool = False, 
                enable_risk_analysis: bool = False, enable_connection_mapping: bool = False,
                enable_source_validation: bool = False) -> DeepResearchAgent:
    """
    Factory function to create a research agent.
    
    Args:
        provider: AI provider to use ("gemini" or "perplexity"). If None, uses config default.
        enable_extraction: Whether to enable deep fact extraction (requires spaCy)
        enable_risk_analysis: Whether to enable risk pattern recognition
        enable_connection_mapping: Whether to enable relationship graph building
        enable_source_validation: Whether to enable enhanced source validation
    
    Returns:
        DeepResearchAgent: Initialized agent
    """
    return DeepResearchAgent(
        provider=provider,
        enable_extraction=enable_extraction,
        enable_risk_analysis=enable_risk_analysis,
        enable_connection_mapping=enable_connection_mapping,
        enable_source_validation=enable_source_validation
    )


# Convenience function for quick research
def research(query: str, max_iterations: int = 3, provider: Optional[str] = None, 
             enable_extraction: bool = False, enable_risk_analysis: bool = False,
             enable_connection_mapping: bool = False, enable_source_validation: bool = False) -> Dict[str, Any]:
    """
    Quick research function.
    
    Args:
        query: Research question
        max_iterations: Maximum iterations
        provider: AI provider to use ("gemini" or "perplexity"). If None, uses config default.
        enable_extraction: Whether to enable deep fact extraction (requires spaCy)
        enable_risk_analysis: Whether to enable risk pattern recognition
        enable_connection_mapping: Whether to enable relationship graph building
        enable_source_validation: Whether to enable enhanced source validation
        
    Returns:
        Dict: Research results
    """
    agent = create_agent(
        provider=provider,
        enable_extraction=enable_extraction,
        enable_risk_analysis=enable_risk_analysis,
        enable_connection_mapping=enable_connection_mapping,
        enable_source_validation=enable_source_validation
    )
    return agent.research(query, max_iterations)
