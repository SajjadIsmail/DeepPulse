"""
Source Validation Node - Phase 14
Validates source credibility and fact accuracy using semantic matching and domain scoring.
"""

from typing import Dict, Any, List, Optional
import logging
from src.core.state import AgentState
from src.validation.source_validation import (
    EnhancedSourceValidator,
    SourceCredibilityScorer,
    SemanticSimilarityMatcher,
    CitationQualityAssessor,
    SourceCredibility,
    ValidationResult
)

logger = logging.getLogger(__name__)


class SourceValidationNode:
    """
    LangGraph node for enhanced source validation.
    
    Validates sources and facts from search results using:
    - Domain credibility scoring (5-tier system)
    - Semantic similarity matching
    - Citation quality assessment
    - Cross-referencing across sources
    """
    
    def __init__(self):
        """Initialize validation components."""
        self.validator = EnhancedSourceValidator()
        self.credibility_scorer = SourceCredibilityScorer()
        self.similarity_matcher = SemanticSimilarityMatcher()
        self.citation_assessor = CitationQualityAssessor()
        logger.info("SourceValidationNode initialized")
    
    def __call__(self, state: AgentState) -> AgentState:
        """
        Validate sources and facts from search results.
        
        Args:
            state: Current agent state
            
        Returns:
            AgentState: Updated state with validation results
        """
        logger.info("=== Source Validation Node Executing ===")
        
        try:
            # Extract sources from search results
            sources = self._extract_sources_from_state(state)
            
            if not sources:
                logger.warning("No sources found in state to validate")
                return {
                    **state,
                    "source_credibility": {},
                    "validation_results": [],
                    "validation_error": "No sources found to validate"
                }
            
            logger.info(f"Validating {len(sources)} sources")
            
            # Score source credibility
            credibility_scores = self._score_sources(sources)
            
            # Extract and validate facts (if extraction data available)
            validation_results = []
            if state.get("aggregated_extraction"):
                facts = self._extract_facts_from_state(state)
                if facts:
                    logger.info(f"Validating {len(facts)} facts across sources")
                    validation_results = self._validate_facts(facts, sources)
            
            # Generate validation summary
            validation_summary = self._generate_validation_summary(
                credibility_scores, validation_results
            )
            
            logger.info(f"Source validation complete: {len(credibility_scores)} sources scored, "
                       f"{len(validation_results)} facts validated")
            
            return {
                **state,
                "source_credibility": credibility_scores,
                "validation_results": [r.to_dict() for r in validation_results],
                "validation_error": None
            }
            
        except Exception as e:
            logger.error(f"Source validation error: {e}", exc_info=True)
            return {
                **state,
                "source_credibility": {},
                "validation_results": [],
                "validation_error": str(e)
            }
    
    def _extract_sources_from_state(self, state: AgentState) -> List[Dict[str, str]]:
        """
        Extract unique sources from search results.
        
        Args:
            state: Agent state
            
        Returns:
            List of sources with url, title, content
        """
        sources = []
        seen_urls = set()
        
        # Extract from search results
        search_results = state.get("search_results", [])
        for result in search_results:
            url = result.get("url")
            if url and url not in seen_urls:
                sources.append({
                    "url": url,
                    "title": result.get("title", ""),
                    "content": result.get("content", "")
                })
                seen_urls.add(url)
        
        # Extract from aggregated extraction (if available)
        aggregated = state.get("aggregated_extraction", {})
        if aggregated:
            verified_facts = aggregated.get("verified_facts", [])
            for fact in verified_facts:
                for source in fact.get("sources", []):
                    url = source.get("url")
                    if url and url not in seen_urls:
                        sources.append({
                            "url": url,
                            "title": source.get("title", ""),
                            "content": ""  # Content may not be available
                        })
                        seen_urls.add(url)
        
        return sources
    
    def _score_sources(self, sources: List[Dict[str, str]]) -> Dict[str, Dict[str, Any]]:
        """
        Score credibility for all sources.
        
        Args:
            sources: List of source dictionaries
            
        Returns:
            Dict mapping URL to credibility info
        """
        scores = {}
        
        for source in sources:
            url = source["url"]
            try:
                credibility = self.credibility_scorer.score_source(url)
                
                # Also assess citation quality
                citation_quality = self.citation_assessor.assess_citation(url)
                
                scores[url] = {
                    "url": url,
                    "title": source.get("title", ""),
                    "credibility_score": credibility.credibility_score,
                    "credibility_tier": credibility.tier,
                    "is_primary_source": credibility.is_primary,
                    "credibility_factors": credibility.factors,
                    "citation_quality": citation_quality["quality_score"],
                    "citation_recommendation": citation_quality["recommendation"]
                }
                
                logger.debug(f"Scored {url}: tier={credibility.tier}, "
                           f"score={credibility.credibility_score:.2f}")
                
            except Exception as e:
                logger.warning(f"Failed to score source {url}: {e}")
                scores[url] = {
                    "url": url,
                    "title": source.get("title", ""),
                    "credibility_score": 0.5,  # Default neutral score
                    "credibility_tier": 3,
                    "is_primary_source": False,
                    "credibility_factors": {"error": str(e)},
                    "citation_quality": 0.5,
                    "citation_recommendation": "Unknown quality"
                }
        
        return scores
    
    def _extract_facts_from_state(self, state: AgentState) -> List[Dict[str, Any]]:
        """
        Extract facts from aggregated extraction data.
        
        Args:
            state: Agent state
            
        Returns:
            List of fact dictionaries
        """
        facts = []
        aggregated = state.get("aggregated_extraction", {})
        
        if not aggregated:
            return facts
        
        # Extract verified facts
        verified_facts = aggregated.get("verified_facts", [])
        for fact in verified_facts:
            facts.append({
                "fact": fact.get("fact", ""),
                "sources": [s.get("url") for s in fact.get("sources", [])]
            })
        
        # Extract entity facts (biographical data, financial connections, etc.)
        entities = aggregated.get("entities", [])
        for entity in entities:
            bio_data = entity.get("biographical_data", {})
            if bio_data:
                for key, value in bio_data.items():
                    if value:
                        facts.append({
                            "fact": f"{entity.get('name', 'Unknown')} {key}: {value}",
                            "sources": entity.get("sources", [])
                        })
        
        return facts
    
    def _validate_facts(self, facts: List[Dict[str, Any]], 
                       sources: List[Dict[str, str]]) -> List[ValidationResult]:
        """
        Validate facts using source credibility and cross-referencing.
        
        Args:
            facts: List of fact dictionaries
            sources: List of all sources
            
        Returns:
            List of ValidationResult objects
        """
        results = []
        
        # Build source URL to credibility mapping
        source_map = {s["url"]: s for s in sources}
        
        for fact_data in facts:
            fact_text = fact_data["fact"]
            fact_sources = fact_data["sources"]
            
            # Get credibility scores for fact's sources
            source_credibilities = []
            for url in fact_sources:
                if url in source_map:
                    cred = self.credibility_scorer.score_source(url)
                    source_credibilities.append(cred)
            
            # Validate the fact
            if source_credibilities:
                result = self.validator.validate_fact(fact_text, source_credibilities)
                results.append(result)
                
                logger.debug(f"Validated: '{fact_text[:50]}...' -> "
                           f"{'VALIDATED' if result.is_validated else 'NOT VALIDATED'} "
                           f"(confidence: {result.confidence:.2f})")
        
        return results
    
    def _generate_validation_summary(self, credibility_scores: Dict[str, Dict],
                                    validation_results: List[ValidationResult]) -> Dict[str, Any]:
        """
        Generate summary of validation results.
        
        Args:
            credibility_scores: Source credibility scores
            validation_results: Fact validation results
            
        Returns:
            Summary dictionary
        """
        # Source credibility summary
        tier_counts = {}
        for source_data in credibility_scores.values():
            tier = source_data["credibility_tier"]
            tier_counts[tier] = tier_counts.get(tier, 0) + 1
        
        # Fact validation summary
        validated_count = sum(1 for r in validation_results if r.is_validated)
        avg_confidence = (sum(r.confidence for r in validation_results) / len(validation_results)
                         if validation_results else 0.0)
        
        summary = {
            "total_sources": len(credibility_scores),
            "source_tier_distribution": tier_counts,
            "primary_sources_count": sum(1 for s in credibility_scores.values() 
                                        if s["is_primary_source"]),
            "total_facts": len(validation_results),
            "validated_facts": validated_count,
            "unvalidated_facts": len(validation_results) - validated_count,
            "average_confidence": avg_confidence
        }
        
        logger.info(f"Validation Summary: {summary}")
        return summary
    
    def validate_specific_claim(self, claim: str, sources: List[str]) -> ValidationResult:
        """
        Validate a specific claim against provided sources.
        
        Args:
            claim: Claim to validate
            sources: List of source URLs
            
        Returns:
            ValidationResult
        """
        source_credibilities = [
            self.credibility_scorer.score_source(url) for url in sources
        ]
        
        return self.validator.validate_fact(claim, source_credibilities)
    
    def find_similar_claims(self, claim: str, all_claims: List[str], 
                           threshold: float = 0.7) -> List[tuple]:
        """
        Find claims similar to a given claim.
        
        Args:
            claim: Reference claim
            all_claims: List of all claims to compare
            threshold: Similarity threshold
            
        Returns:
            List of (claim, similarity_score) tuples
        """
        similar = []
        
        for other_claim in all_claims:
            if claim != other_claim:
                similarity = self.similarity_matcher.calculate_similarity(claim, other_claim)
                if similarity.similarity_score >= threshold:
                    similar.append((other_claim, similarity.similarity_score))
        
        # Sort by similarity score descending
        similar.sort(key=lambda x: x[1], reverse=True)
        return similar
