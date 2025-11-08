"""
Risk Assessment Node for LangGraph Workflow
Analyzes extracted data for red flags, conflicts, and inconsistencies.
"""

from typing import Dict, Any
import logging
from src.analysis.risk_analysis import RiskAnalyzer, RiskAssessment

logger = logging.getLogger(__name__)


class RiskAssessmentNode:
    """
    LangGraph node for risk pattern recognition.
    
    Analyzes aggregated extraction data to identify:
    - Conflicts between sources
    - Timeline inconsistencies
    - Red flags and suspicious patterns
    - Financial irregularities
    - Missing critical information
    
    Generates comprehensive risk assessment with severity levels and recommendations.
    """
    
    def __init__(self):
        """Initialize risk assessment node."""
        self.risk_analyzer = RiskAnalyzer()
        logger.info("Risk assessment node initialized")
    
    def __call__(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute risk assessment on current state.
        
        Args:
            state: Current agent state with extraction data
            
        Returns:
            Updated state with risk assessment
        """
        logger.info("=== Risk Assessment Node ===")
        
        # Check if risk analysis is enabled
        if not state.get('enable_risk_analysis', False):
            logger.info("Risk analysis disabled - skipping")
            return state
        
        try:
            # Get aggregated extraction data
            extracted_data = state.get('aggregated_extraction', {})
            
            if not extracted_data:
                logger.warning("No extraction data available for risk analysis")
                return {
                    **state,
                    'risk_assessment': None,
                    'risk_error': "No extraction data available"
                }
            
            # Get analysis text if available
            analysis_text = self._collect_analysis_text(state)
            
            # Get subject name
            subject = self._extract_subject_name(extracted_data, state)
            
            # Perform risk analysis
            logger.info(f"Analyzing risk for: {subject}")
            risk_assessment = self.risk_analyzer.analyze_risk(
                extracted_data=extracted_data,
                analysis_text=analysis_text,
                subject=subject
            )
            
            # Log results
            self._log_risk_results(risk_assessment)
            
            # Update state
            return {
                **state,
                'risk_assessment': risk_assessment.to_dict(),
                'risk_error': None
            }
            
        except Exception as e:
            logger.error(f"Risk assessment error: {e}", exc_info=True)
            return {
                **state,
                'risk_assessment': None,
                'risk_error': str(e)
            }
    
    def _collect_analysis_text(self, state: Dict[str, Any]) -> str:
        """
        Collect all analysis text for scanning.
        
        Args:
            state: Current agent state
            
        Returns:
            Combined analysis text
        """
        texts = []
        
        # Get web search results
        for result in state.get('search_results', []):
            if result.get('content'):
                texts.append(result['content'])
        
        # Get analysis summaries
        for analysis in state.get('analysis_summaries', []):
            if isinstance(analysis, str):
                texts.append(analysis)
            elif isinstance(analysis, dict) and 'summary' in analysis:
                texts.append(analysis['summary'])
        
        # Get final answer if available
        if state.get('final_answer'):
            texts.append(state['final_answer'])
        
        return " ".join(texts)
    
    def _extract_subject_name(self, extracted_data: Dict[str, Any], 
                             state: Dict[str, Any]) -> str:
        """
        Extract subject name from data or query.
        
        Args:
            extracted_data: Extracted data
            state: Current state
            
        Returns:
            Subject name
        """
        # Try biographical data first
        biographical = extracted_data.get('biographical', {})
        if biographical.get('name'):
            return biographical['name']
        
        # Try to get from query
        query = state.get('query', '')
        
        # Simple heuristic: look for capitalized words (person names)
        import re
        capitalized = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', query)
        if capitalized:
            return capitalized[0]
        
        return "Subject"
    
    def _log_risk_results(self, assessment: RiskAssessment):
        """
        Log risk assessment results.
        
        Args:
            assessment: Risk assessment results
        """
        logger.info(f"Risk Level: {assessment.overall_risk_level.value.upper()}")
        logger.info(f"Risk Score: {assessment.risk_score:.1f}/100")
        logger.info(f"Red Flags: {len(assessment.red_flags)}")
        logger.info(f"Conflicts: {assessment.conflicting_facts}")
        logger.info(f"Inconsistencies: {len(assessment.inconsistencies)}")
        
        # Log critical red flags
        critical_flags = [f for f in assessment.red_flags 
                         if f.severity.value == 'critical']
        if critical_flags:
            logger.warning(f"⚠️ {len(critical_flags)} CRITICAL red flags detected!")
            for flag in critical_flags:
                logger.warning(f"  - {flag.description}")
        
        # Log high severity flags
        high_flags = [f for f in assessment.red_flags 
                     if f.severity.value == 'high']
        if high_flags:
            logger.warning(f"⚠️ {len(high_flags)} HIGH severity red flags:")
            for flag in high_flags[:3]:  # Show first 3
                logger.warning(f"  - {flag.description}")


def create_risk_node() -> RiskAssessmentNode:
    """Create and return a RiskAssessmentNode instance."""
    return RiskAssessmentNode()
