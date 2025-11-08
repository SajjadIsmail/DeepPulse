"""
Validation Module
Contains source validation and credibility assessment components.
"""

from .source_validation import (
    EnhancedSourceValidator,
    SourceCredibilityScorer,
    SemanticSimilarityMatcher,
    CitationQualityAssessor,
    SourceCredibility,
    FactSimilarity,
    ValidationResult,
    DOMAIN_CREDIBILITY
)

__all__ = [
    'EnhancedSourceValidator',
    'SourceCredibilityScorer',
    'SemanticSimilarityMatcher',
    'CitationQualityAssessor',
    'SourceCredibility',
    'FactSimilarity',
    'ValidationResult',
    'DOMAIN_CREDIBILITY'
]
