"""
Enhanced Source Validation Module
Phase 14: Advanced source credibility scoring and cross-referencing.

Implements:
- Source credibility ranking based on domain reputation
- Semantic similarity matching for fact verification
- Citation quality assessment
- Advanced cross-referencing with temporal validation
"""

from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from collections import defaultdict
import re
from urllib.parse import urlparse


# Domain credibility tiers
DOMAIN_CREDIBILITY = {
    # Tier 1: Academic and Government (0.9-1.0)
    'edu': 0.95,
    'gov': 0.95,
    'ac.uk': 0.95,
    'nih.gov': 1.0,
    'nature.com': 0.95,
    'science.org': 0.95,
    
    # Tier 2: Major News Organizations (0.7-0.85)
    'nytimes.com': 0.85,
    'wsj.com': 0.85,
    'reuters.com': 0.85,
    'bloomberg.com': 0.85,
    'bbc.com': 0.85,
    'theguardian.com': 0.80,
    'washingtonpost.com': 0.80,
    'apnews.com': 0.85,
    'ft.com': 0.85,
    
    # Tier 3: Tech/Business Publications (0.6-0.75)
    'techcrunch.com': 0.70,
    'wired.com': 0.70,
    'forbes.com': 0.65,
    'businessinsider.com': 0.65,
    'theverge.com': 0.70,
    'arstechnica.com': 0.75,
    
    # Tier 4: Wikipedia and Encyclopedias (0.6-0.7)
    'wikipedia.org': 0.65,
    'britannica.com': 0.75,
    
    # Tier 5: Social Media and Blogs (0.3-0.5)
    'twitter.com': 0.30,
    'x.com': 0.30,
    'facebook.com': 0.25,
    'reddit.com': 0.40,
    'medium.com': 0.50,
    'substack.com': 0.50,
}


@dataclass
class SourceCredibility:
    """Source credibility assessment."""
    url: str
    domain: str
    credibility_score: float  # 0-1
    tier: int  # 1-5
    factors: Dict[str, float] = field(default_factory=dict)
    is_primary: bool = False
    timestamp: Optional[str] = None
    
    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.utcnow().isoformat()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'url': self.url,
            'domain': self.domain,
            'credibility_score': self.credibility_score,
            'tier': self.tier,
            'factors': self.factors,
            'is_primary': self.is_primary,
            'timestamp': self.timestamp
        }


@dataclass
class FactSimilarity:
    """Similarity comparison between two facts."""
    fact1: str
    fact2: str
    similarity_score: float  # 0-1
    method: str  # 'word_overlap', 'semantic', 'exact'
    matching_elements: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'fact1': self.fact1[:100],  # Truncate for display
            'fact2': self.fact2[:100],
            'similarity_score': self.similarity_score,
            'method': self.method,
            'matching_elements': self.matching_elements
        }


@dataclass
class ValidationResult:
    """Result of source validation and cross-referencing."""
    fact: str
    is_validated: bool
    confidence: float
    supporting_sources: List[str] = field(default_factory=list)
    conflicting_sources: List[str] = field(default_factory=list)
    credibility_scores: Dict[str, float] = field(default_factory=dict)
    validation_notes: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'fact': self.fact,
            'is_validated': self.is_validated,
            'confidence': self.confidence,
            'supporting_sources': self.supporting_sources,
            'conflicting_sources': self.conflicting_sources,
            'credibility_scores': self.credibility_scores,
            'validation_notes': self.validation_notes
        }


class SourceCredibilityScorer:
    """Scores source credibility based on domain and other factors."""
    
    def __init__(self):
        """Initialize credibility scorer."""
        self.domain_scores = DOMAIN_CREDIBILITY.copy()
        self.scored_sources: Dict[str, SourceCredibility] = {}
    
    def score_source(self, url: str) -> SourceCredibility:
        """
        Score a source's credibility.
        
        Args:
            url: Source URL
            
        Returns:
            SourceCredibility with score and factors
        """
        # Parse URL
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        
        # Remove www prefix
        if domain.startswith('www.'):
            domain = domain[4:]
        
        # Base score from domain
        base_score = self._get_domain_score(domain)
        
        # Factor adjustments
        factors = {
            'domain_reputation': base_score
        }
        
        # Adjust for HTTPS
        if parsed.scheme == 'https':
            factors['secure_connection'] = 0.05
        else:
            factors['secure_connection'] = -0.05
        
        # Adjust for path depth (deeper paths may be less authoritative)
        path_depth = len([p for p in parsed.path.split('/') if p])
        if path_depth > 5:
            factors['path_depth'] = -0.05
        else:
            factors['path_depth'] = 0.0
        
        # Check if primary source indicators
        is_primary = self._is_primary_source(url, domain)
        if is_primary:
            factors['primary_source'] = 0.10
        
        # Calculate final score
        final_score = base_score
        for factor_name, adjustment in factors.items():
            if factor_name != 'domain_reputation':
                final_score += adjustment
        
        final_score = max(0.0, min(1.0, final_score))
        
        # Determine tier
        tier = self._score_to_tier(final_score)
        
        credibility = SourceCredibility(
            url=url,
            domain=domain,
            credibility_score=final_score,
            tier=tier,
            factors=factors,
            is_primary=is_primary
        )
        
        self.scored_sources[url] = credibility
        return credibility
    
    def _get_domain_score(self, domain: str) -> float:
        """Get base credibility score for domain."""
        # Check exact match
        if domain in self.domain_scores:
            return self.domain_scores[domain]
        
        # Check TLD
        if domain.endswith('.edu'):
            return 0.90
        elif domain.endswith('.gov'):
            return 0.90
        elif domain.endswith('.org'):
            return 0.60
        elif domain.endswith('.ac.uk'):
            return 0.90
        
        # Unknown domain - neutral score
        return 0.50
    
    def _is_primary_source(self, url: str, domain: str) -> bool:
        """Check if source appears to be primary."""
        # Government sites
        if domain.endswith('.gov'):
            return True
        
        # Academic institutions
        if domain.endswith('.edu') or domain.endswith('.ac.uk'):
            return True
        
        # Official company sites (heuristic: no news/blog/press in path)
        parsed = urlparse(url)
        path_lower = parsed.path.lower()
        
        if any(term in path_lower for term in ['/news/', '/blog/', '/press/', '/article/']):
            return False
        
        # Check for official indicators
        if any(term in path_lower for term in ['/about/', '/official/', '/report/']):
            return True
        
        return False
    
    def _score_to_tier(self, score: float) -> int:
        """Convert score to tier (1-5)."""
        if score >= 0.85:
            return 1
        elif score >= 0.70:
            return 2
        elif score >= 0.55:
            return 3
        elif score >= 0.40:
            return 4
        else:
            return 5


class SemanticSimilarityMatcher:
    """
    Matches facts using semantic similarity.
    
    Note: This implementation uses word-based similarity.
    For production, integrate with embeddings (OpenAI, sentence-transformers, etc.)
    """
    
    def __init__(self):
        """Initialize similarity matcher."""
        self.stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were', 'been',
            'be', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would',
            'could', 'should', 'may', 'might', 'can'
        }
    
    def calculate_similarity(self, fact1: str, fact2: str) -> FactSimilarity:
        """
        Calculate similarity between two facts.
        
        Args:
            fact1: First fact
            fact2: Second fact
            
        Returns:
            FactSimilarity with score and matching elements
        """
        # Normalize
        fact1_lower = fact1.lower().strip()
        fact2_lower = fact2.lower().strip()
        
        # Check exact match
        if fact1_lower == fact2_lower:
            return FactSimilarity(
                fact1=fact1,
                fact2=fact2,
                similarity_score=1.0,
                method='exact',
                matching_elements=[fact1]
            )
        
        # Tokenize and remove stop words
        words1 = self._tokenize(fact1_lower)
        words2 = self._tokenize(fact2_lower)
        
        # Remove stop words
        words1_filtered = words1 - self.stop_words
        words2_filtered = words2 - self.stop_words
        
        if not words1_filtered or not words2_filtered:
            return FactSimilarity(
                fact1=fact1,
                fact2=fact2,
                similarity_score=0.0,
                method='word_overlap',
                matching_elements=[]
            )
        
        # Calculate Jaccard similarity
        intersection = words1_filtered.intersection(words2_filtered)
        union = words1_filtered.union(words2_filtered)
        
        similarity = len(intersection) / len(union)
        
        # Bonus for matching proper nouns (capitalized words)
        proper_nouns1 = self._extract_proper_nouns(fact1)
        proper_nouns2 = self._extract_proper_nouns(fact2)
        common_proper = proper_nouns1.intersection(proper_nouns2)
        
        if common_proper:
            similarity += 0.1 * len(common_proper)
            similarity = min(1.0, similarity)
        
        # Bonus for matching numbers
        numbers1 = self._extract_numbers(fact1)
        numbers2 = self._extract_numbers(fact2)
        common_numbers = numbers1.intersection(numbers2)
        
        if common_numbers:
            similarity += 0.05 * len(common_numbers)
            similarity = min(1.0, similarity)
        
        matching_elements = list(intersection)
        if common_proper:
            matching_elements.extend(list(common_proper))
        
        return FactSimilarity(
            fact1=fact1,
            fact2=fact2,
            similarity_score=similarity,
            method='word_overlap',
            matching_elements=matching_elements
        )
    
    def _tokenize(self, text: str) -> set:
        """Tokenize text into words."""
        # Simple word extraction
        words = re.findall(r'\b[a-z]+\b', text.lower())
        return set(words)
    
    def _extract_proper_nouns(self, text: str) -> set:
        """Extract capitalized words (likely proper nouns)."""
        # Find capitalized words not at sentence start
        words = re.findall(r'\b[A-Z][a-z]+\b', text)
        return set(words)
    
    def _extract_numbers(self, text: str) -> set:
        """Extract numbers from text."""
        numbers = re.findall(r'\b\d+(?:,\d{3})*(?:\.\d+)?\b', text)
        return set(numbers)
    
    def find_similar_facts(self, target_fact: str, fact_list: List[str],
                          threshold: float = 0.7) -> List[Tuple[str, float]]:
        """
        Find similar facts from a list.
        
        Args:
            target_fact: Fact to match
            fact_list: List of facts to search
            threshold: Minimum similarity threshold
            
        Returns:
            List of (fact, similarity_score) tuples
        """
        similar = []
        
        for fact in fact_list:
            similarity = self.calculate_similarity(target_fact, fact)
            if similarity.similarity_score >= threshold:
                similar.append((fact, similarity.similarity_score))
        
        # Sort by similarity
        similar.sort(key=lambda x: x[1], reverse=True)
        return similar


class CitationQualityAssessor:
    """Assesses the quality and reliability of citations."""
    
    def __init__(self):
        """Initialize citation assessor."""
        self.credibility_scorer = SourceCredibilityScorer()
    
    def assess_citation(self, url: str, context: Optional[str] = None) -> Dict[str, Any]:
        """
        Assess citation quality.
        
        Args:
            url: Citation URL
            context: Optional context where citation appears
            
        Returns:
            Assessment with quality metrics
        """
        # Get credibility score
        credibility = self.credibility_scorer.score_source(url)
        
        # Parse URL for quality indicators
        parsed = urlparse(url)
        
        quality_factors = {}
        
        # Check for specific content types
        path = parsed.path.lower()
        
        if '/research/' in path or '/study/' in path:
            quality_factors['research_content'] = 0.10
        
        if '/report/' in path or '/white-paper/' in path:
            quality_factors['authoritative_content'] = 0.10
        
        if '/blog/' in path or '/opinion/' in path:
            quality_factors['opinion_content'] = -0.10
        
        # Check for date in URL (fresher content)
        if re.search(r'/20\d{2}/', path):
            quality_factors['dated_content'] = 0.05
        
        # Calculate overall quality
        quality_score = credibility.credibility_score
        for factor, adjustment in quality_factors.items():
            quality_score += adjustment
        
        quality_score = max(0.0, min(1.0, quality_score))
        
        return {
            'url': url,
            'quality_score': quality_score,
            'credibility': credibility.to_dict(),
            'quality_factors': quality_factors,
            'recommendation': self._get_recommendation(quality_score)
        }
    
    def _get_recommendation(self, quality_score: float) -> str:
        """Get recommendation based on quality score."""
        if quality_score >= 0.85:
            return "Highly reliable - use as primary source"
        elif quality_score >= 0.70:
            return "Reliable - good for verification"
        elif quality_score >= 0.55:
            return "Moderately reliable - cross-reference recommended"
        elif quality_score >= 0.40:
            return "Lower reliability - verify with better sources"
        else:
            return "Low reliability - use with caution"


class EnhancedSourceValidator:
    """
    Main coordinator for enhanced source validation.
    
    Combines credibility scoring, semantic matching, and citation assessment
    for comprehensive fact validation.
    """
    
    def __init__(self):
        """Initialize enhanced validator."""
        self.credibility_scorer = SourceCredibilityScorer()
        self.similarity_matcher = SemanticSimilarityMatcher()
        self.citation_assessor = CitationQualityAssessor()
    
    def validate_fact(self, fact: str,
                     sources: List[str],
                     all_facts: Optional[List[Dict[str, Any]]] = None) -> ValidationResult:
        """
        Validate a fact across sources with credibility weighting.
        
        Args:
            fact: Fact to validate
            sources: List of source URLs supporting this fact
            all_facts: Optional list of all facts for cross-referencing
            
        Returns:
            ValidationResult with credibility-weighted assessment
        """
        supporting_sources = []
        conflicting_sources = []
        credibility_scores = {}
        validation_notes = []
        
        # Score each source
        total_credibility = 0.0
        for source in sources:
            cred = self.credibility_scorer.score_source(source)
            credibility_scores[source] = cred.credibility_score
            total_credibility += cred.credibility_score
            supporting_sources.append(source)
            
            # Add note for low-credibility sources
            if cred.credibility_score < 0.40:
                validation_notes.append(f"Low credibility source ({cred.tier}): {cred.domain}")
        
        # Calculate weighted confidence
        avg_credibility = total_credibility / len(sources) if sources else 0.0
        
        # Bonus for multiple sources
        source_count_bonus = min(0.2, len(sources) * 0.05)
        
        # Check for similar facts in all_facts (cross-referencing)
        if all_facts:
            similar_facts = self._find_similar_facts(fact, all_facts)
            if similar_facts:
                validation_notes.append(f"Corroborated by {len(similar_facts)} similar facts")
                source_count_bonus += 0.1
        
        final_confidence = min(1.0, avg_credibility + source_count_bonus)
        
        # Determine if validated (requires sufficient confidence and sources)
        is_validated = final_confidence >= 0.60 and len(sources) >= 2
        
        if is_validated:
            validation_notes.append("✓ Fact validated by multiple credible sources")
        elif final_confidence >= 0.50:
            validation_notes.append("⚠ Moderate confidence - additional verification recommended")
        else:
            validation_notes.append("✗ Low confidence - requires stronger sources")
        
        return ValidationResult(
            fact=fact,
            is_validated=is_validated,
            confidence=final_confidence,
            supporting_sources=supporting_sources,
            conflicting_sources=conflicting_sources,
            credibility_scores=credibility_scores,
            validation_notes=validation_notes
        )
    
    def _find_similar_facts(self, target_fact: str,
                           all_facts: List[Dict[str, Any]],
                           threshold: float = 0.7) -> List[Dict[str, Any]]:
        """Find similar facts for cross-referencing."""
        similar = []
        
        for fact_data in all_facts:
            fact_text = fact_data.get('fact', '')
            if not fact_text or fact_text == target_fact:
                continue
            
            similarity = self.similarity_matcher.calculate_similarity(target_fact, fact_text)
            if similarity.similarity_score >= threshold:
                similar.append({
                    'fact': fact_text,
                    'similarity': similarity.similarity_score,
                    'sources': fact_data.get('sources', [])
                })
        
        return similar
    
    def validate_multiple_facts(self, facts: List[Dict[str, Any]]) -> List[ValidationResult]:
        """
        Validate multiple facts with cross-referencing.
        
        Args:
            facts: List of fact dictionaries with 'fact' and 'sources' keys
            
        Returns:
            List of validation results
        """
        results = []
        
        for fact_data in facts:
            fact = fact_data.get('fact', '')
            sources = fact_data.get('sources', [])
            
            if not fact or not sources:
                continue
            
            result = self.validate_fact(fact, sources, all_facts=facts)
            results.append(result)
        
        return results


def create_source_validator() -> EnhancedSourceValidator:
    """Create and return an EnhancedSourceValidator instance."""
    return EnhancedSourceValidator()
