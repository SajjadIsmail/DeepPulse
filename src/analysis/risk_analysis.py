"""
Risk Pattern Recognition and Analysis Module
Phase 12: Identifies red flags, inconsistencies, and concerning patterns.
"""

from typing import List, Dict, Any, Optional, Set, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from collections import defaultdict
import re
from enum import Enum


class RiskLevel(str, Enum):
    """Risk severity levels."""
    CRITICAL = "critical"      # Severe red flags requiring immediate attention
    HIGH = "high"             # Significant concerns
    MEDIUM = "medium"         # Moderate concerns
    LOW = "low"              # Minor inconsistencies
    CLEAR = "clear"          # No risks detected


class RedFlagType(str, Enum):
    """Types of red flags."""
    CONFLICT = "conflict"                    # Contradictory information
    INCONSISTENCY = "inconsistency"          # Timeline or factual inconsistencies
    SUSPICIOUS_PATTERN = "suspicious_pattern" # Unusual behavioral patterns
    MISSING_INFO = "missing_info"            # Critical information gaps
    CREDIBILITY = "credibility"              # Source reliability issues
    TEMPORAL = "temporal"                    # Time-based anomalies
    FINANCIAL = "financial"                  # Financial irregularities
    ASSOCIATION = "association"              # Concerning relationships


@dataclass
class RedFlag:
    """Represents a detected red flag or risk indicator."""
    flag_type: RedFlagType
    severity: RiskLevel
    description: str
    evidence: List[str] = field(default_factory=list)
    sources: List[str] = field(default_factory=list)
    confidence: float = 0.5
    timestamp: Optional[str] = None
    
    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.utcnow().isoformat()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'flag_type': self.flag_type.value,
            'severity': self.severity.value,
            'description': self.description,
            'evidence': self.evidence,
            'sources': self.sources,
            'confidence': self.confidence,
            'timestamp': self.timestamp
        }


@dataclass
class RiskAssessment:
    """Complete risk assessment for an entity or topic."""
    subject: str
    overall_risk_level: RiskLevel
    risk_score: float  # 0-100
    red_flags: List[RedFlag] = field(default_factory=list)
    inconsistencies: List[Dict[str, Any]] = field(default_factory=list)
    verified_facts: int = 0
    conflicting_facts: int = 0
    missing_critical_info: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    timestamp: Optional[str] = None
    
    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.utcnow().isoformat()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'subject': self.subject,
            'overall_risk_level': self.overall_risk_level.value,
            'risk_score': self.risk_score,
            'red_flags': [rf.to_dict() for rf in self.red_flags],
            'red_flags_count': len(self.red_flags),
            'red_flags_by_severity': self._count_by_severity(),
            'inconsistencies': self.inconsistencies,
            'verified_facts': self.verified_facts,
            'conflicting_facts': self.conflicting_facts,
            'missing_critical_info': self.missing_critical_info,
            'recommendations': self.recommendations,
            'timestamp': self.timestamp
        }
    
    def _count_by_severity(self) -> Dict[str, int]:
        """Count red flags by severity."""
        counts = {level.value: 0 for level in RiskLevel}
        for flag in self.red_flags:
            counts[flag.severity.value] += 1
        return counts


class ConflictDetector:
    """Detects conflicts and contradictions in extracted information."""
    
    def __init__(self):
        """Initialize conflict detector."""
        self.conflicts_found: List[Dict[str, Any]] = []
    
    def detect_conflicts(self, facts: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Detect contradictions between facts.
        
        Args:
            facts: List of fact dictionaries with 'fact', 'sources', 'confidence'
            
        Returns:
            List of detected conflicts
        """
        conflicts = []
        
        # Group facts by category
        facts_by_category = defaultdict(list)
        for fact in facts:
            category = fact.get('category', 'general')
            facts_by_category[category].append(fact)
        
        # Check for conflicts within each category
        for category, category_facts in facts_by_category.items():
            for i, fact1 in enumerate(category_facts):
                for fact2 in category_facts[i+1:]:
                    conflict = self._check_fact_conflict(fact1, fact2, category)
                    if conflict:
                        conflicts.append(conflict)
        
        self.conflicts_found = conflicts
        return conflicts
    
    def _check_fact_conflict(self, fact1: Dict[str, Any], fact2: Dict[str, Any], 
                            category: str) -> Optional[Dict[str, Any]]:
        """
        Check if two facts conflict.
        
        Args:
            fact1: First fact
            fact2: Second fact
            category: Fact category
            
        Returns:
            Conflict details if found, None otherwise
        """
        fact1_text = fact1.get('fact', '').lower()
        fact2_text = fact2.get('fact', '').lower()
        
        # Check for direct contradictions with negation words
        negation_patterns = [
            (r'\bnot\b', r'(?<!not\s)\b'),  # "is not" vs "is"
            (r'\bnever\b', r'\balways\b'),  # "never" vs "always"
            (r'\bno\b', r'\byes\b'),        # "no" vs "yes"
        ]
        
        for neg_pattern, pos_pattern in negation_patterns:
            if re.search(neg_pattern, fact1_text) and re.search(pos_pattern, fact2_text):
                # Check if they're about the same subject
                if self._same_subject(fact1_text, fact2_text):
                    return {
                        'type': 'contradiction',
                        'category': category,
                        'fact1': fact1.get('fact'),
                        'fact2': fact2.get('fact'),
                        'sources1': fact1.get('supporting_sources', []),
                        'sources2': fact2.get('supporting_sources', []),
                        'severity': 'high'
                    }
        
        # Check for numerical conflicts (different amounts, dates, etc.)
        numbers1 = re.findall(r'\d+(?:,\d{3})*(?:\.\d+)?', fact1_text)
        numbers2 = re.findall(r'\d+(?:,\d{3})*(?:\.\d+)?', fact2_text)
        
        if numbers1 and numbers2 and self._same_subject(fact1_text, fact2_text):
            # If numbers differ significantly, flag as potential conflict
            try:
                num1 = float(numbers1[0].replace(',', ''))
                num2 = float(numbers2[0].replace(',', ''))
                
                if abs(num1 - num2) / max(num1, num2) > 0.1:  # >10% difference
                    return {
                        'type': 'numerical_discrepancy',
                        'category': category,
                        'fact1': fact1.get('fact'),
                        'fact2': fact2.get('fact'),
                        'values': [num1, num2],
                        'sources1': fact1.get('supporting_sources', []),
                        'sources2': fact2.get('supporting_sources', []),
                        'severity': 'medium'
                    }
            except (ValueError, IndexError):
                pass
        
        return None
    
    def _same_subject(self, text1: str, text2: str) -> bool:
        """
        Check if two texts are about the same subject.
        
        Simple word overlap approach. In production, use more sophisticated NLP.
        """
        words1 = set(text1.split())
        words2 = set(text2.split())
        
        # Remove common words
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'is', 'was', 'are', 'were', 'in', 'on', 'at'}
        words1 -= stop_words
        words2 -= stop_words
        
        if not words1 or not words2:
            return False
        
        overlap = len(words1.intersection(words2))
        return overlap >= 2  # At least 2 words in common


class InconsistencyAnalyzer:
    """Analyzes data for temporal and factual inconsistencies."""
    
    def __init__(self):
        """Initialize inconsistency analyzer."""
        self.inconsistencies: List[Dict[str, Any]] = []
    
    def analyze_timeline(self, biographical_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Analyze biographical timeline for inconsistencies.
        
        Args:
            biographical_data: Biographical information
            
        Returns:
            List of timeline inconsistencies
        """
        inconsistencies = []
        
        birth_date = biographical_data.get('birth_date')
        death_date = biographical_data.get('death_date')
        
        # Check death before birth
        if birth_date and death_date:
            if self._date_after(birth_date, death_date):
                inconsistencies.append({
                    'type': 'temporal_impossible',
                    'description': 'Death date appears before birth date',
                    'birth_date': birth_date,
                    'death_date': death_date,
                    'severity': RiskLevel.CRITICAL.value
                })
        
        # Check education timeline
        education = biographical_data.get('education', [])
        for edu in education:
            edu_date = edu.get('year') or edu.get('date')
            if edu_date and birth_date:
                # Check if education before reasonable age
                if self._extract_year(edu_date) - self._extract_year(birth_date) < 5:
                    inconsistencies.append({
                        'type': 'temporal_unlikely',
                        'description': 'Education appears at unrealistic age',
                        'education': edu.get('institution'),
                        'severity': RiskLevel.MEDIUM.value
                    })
        
        self.inconsistencies.extend(inconsistencies)
        return inconsistencies
    
    def analyze_financial_patterns(self, financial_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Analyze financial connections for suspicious patterns.
        
        Args:
            financial_data: List of financial connections
            
        Returns:
            List of suspicious patterns
        """
        patterns = []
        
        # Check for unusually high amounts
        for conn in financial_data:
            amount_str = conn.get('amount', '')
            if 'billion' in amount_str.lower():
                # Extract numeric value
                numbers = re.findall(r'\d+(?:\.\d+)?', amount_str)
                if numbers:
                    value = float(numbers[0])
                    if value > 50:  # >$50 billion
                        patterns.append({
                            'type': 'unusually_large_amount',
                            'description': f'Extremely large financial amount: {amount_str}',
                            'entity': conn.get('entity_name'),
                            'amount': amount_str,
                            'severity': RiskLevel.MEDIUM.value,
                            'requires_verification': True
                        })
        
        # Check for many rapid transactions (if dates available)
        # This would require temporal analysis of connection dates
        
        return patterns
    
    def _date_after(self, date1_str: str, date2_str: str) -> bool:
        """Check if date1 is after date2 (simple string comparison)."""
        try:
            year1 = self._extract_year(date1_str)
            year2 = self._extract_year(date2_str)
            return year1 > year2
        except:
            return False
    
    def _extract_year(self, date_str: str) -> int:
        """Extract year from date string."""
        # Look for 4-digit year
        matches = re.findall(r'\b(19\d{2}|20\d{2})\b', str(date_str))
        if matches:
            return int(matches[0])
        raise ValueError(f"No year found in: {date_str}")


class RedFlagDetector:
    """Detects various types of red flags and concerning patterns."""
    
    def __init__(self):
        """Initialize red flag detector."""
        self.red_flags: List[RedFlag] = []
        
        # Suspicious keywords
        self.financial_red_flags = [
            'fraud', 'scandal', 'investigation', 'lawsuit', 'criminal',
            'alleged', 'controversy', 'settlement', 'fine', 'penalty',
            'indicted', 'convicted', 'bankrupt', 'defaulted'
        ]
        
        self.behavioral_red_flags = [
            'resigned under pressure', 'fired', 'terminated', 'ousted',
            'conflict of interest', 'ethics violation', 'misconduct'
        ]
    
    def detect_red_flags(self, extracted_data: Dict[str, Any], 
                        analysis_text: str = "") -> List[RedFlag]:
        """
        Detect red flags in extracted data and analysis text.
        
        Args:
            extracted_data: Extracted entities and facts
            analysis_text: Analysis text to scan
            
        Returns:
            List of detected red flags
        """
        flags = []
        
        # Scan analysis text for keywords
        flags.extend(self._scan_for_keywords(analysis_text))
        
        # Check for missing critical information
        flags.extend(self._check_missing_info(extracted_data))
        
        # Check financial irregularities
        financial_data = extracted_data.get('financial_connections', [])
        if financial_data:
            flags.extend(self._analyze_financial_flags(financial_data))
        
        # Check for conflicting sources
        if extracted_data.get('conflicting_facts', 0) > 0:
            flags.append(RedFlag(
                flag_type=RedFlagType.CONFLICT,
                severity=RiskLevel.HIGH,
                description=f"Found {extracted_data.get('conflicting_facts')} conflicting facts across sources",
                confidence=0.8
            ))
        
        self.red_flags = flags
        return flags
    
    def _scan_for_keywords(self, text: str) -> List[RedFlag]:
        """Scan text for suspicious keywords."""
        flags = []
        text_lower = text.lower()
        
        # Financial red flags
        for keyword in self.financial_red_flags:
            if keyword in text_lower:
                # Find context
                pattern = rf'.{{0,50}}{keyword}.{{0,50}}'
                matches = re.finditer(pattern, text_lower, re.IGNORECASE)
                for match in matches:
                    flags.append(RedFlag(
                        flag_type=RedFlagType.FINANCIAL,
                        severity=RiskLevel.HIGH if keyword in ['fraud', 'criminal', 'indicted'] else RiskLevel.MEDIUM,
                        description=f"Financial red flag detected: '{keyword}'",
                        evidence=[match.group(0)],
                        confidence=0.7
                    ))
        
        # Behavioral red flags
        for keyword in self.behavioral_red_flags:
            if keyword in text_lower:
                flags.append(RedFlag(
                    flag_type=RedFlagType.SUSPICIOUS_PATTERN,
                    severity=RiskLevel.MEDIUM,
                    description=f"Behavioral concern detected: '{keyword}'",
                    confidence=0.6
                ))
        
        return flags
    
    def _check_missing_info(self, extracted_data: Dict[str, Any]) -> List[RedFlag]:
        """Check for missing critical information."""
        flags = []
        
        biographical = extracted_data.get('biographical', {})
        
        # Check biographical completeness
        critical_fields = ['name', 'birth_date', 'occupations']
        missing = [field for field in critical_fields if not biographical.get(field)]
        
        if missing:
            flags.append(RedFlag(
                flag_type=RedFlagType.MISSING_INFO,
                severity=RiskLevel.LOW if len(missing) == 1 else RiskLevel.MEDIUM,
                description=f"Missing critical biographical information: {', '.join(missing)}",
                confidence=0.5
            ))
        
        return flags
    
    def _analyze_financial_flags(self, financial_data: List[Dict[str, Any]]) -> List[RedFlag]:
        """Analyze financial data for red flags."""
        flags = []
        
        # Check for unusually high transaction counts
        if len(financial_data) > 20:
            flags.append(RedFlag(
                flag_type=RedFlagType.FINANCIAL,
                severity=RiskLevel.LOW,
                description=f"High number of financial connections ({len(financial_data)}) - may require additional scrutiny",
                confidence=0.4
            ))
        
        # Check for low confidence connections
        low_confidence = [f for f in financial_data if f.get('confidence', 1.0) < 0.5]
        if len(low_confidence) > 5:
            flags.append(RedFlag(
                flag_type=RedFlagType.CREDIBILITY,
                severity=RiskLevel.MEDIUM,
                description=f"Many financial connections ({len(low_confidence)}) have low confidence scores",
                confidence=0.6
            ))
        
        return flags


class RiskScorer:
    """Calculates overall risk scores based on detected issues."""
    
    def __init__(self):
        """Initialize risk scorer."""
        self.severity_weights = {
            RiskLevel.CRITICAL: 25,
            RiskLevel.HIGH: 15,
            RiskLevel.MEDIUM: 8,
            RiskLevel.LOW: 3,
            RiskLevel.CLEAR: 0
        }
    
    def calculate_risk_score(self, red_flags: List[RedFlag], 
                            conflicts: List[Dict[str, Any]],
                            inconsistencies: List[Dict[str, Any]]) -> Tuple[float, RiskLevel]:
        """
        Calculate overall risk score and level.
        
        Args:
            red_flags: List of detected red flags
            conflicts: List of conflicts
            inconsistencies: List of inconsistencies
            
        Returns:
            Tuple of (risk_score, risk_level)
        """
        score = 0.0
        
        # Add points for red flags
        for flag in red_flags:
            weight = self.severity_weights.get(flag.severity, 0)
            score += weight * flag.confidence
        
        # Add points for conflicts
        score += len(conflicts) * 10
        
        # Add points for inconsistencies
        for inc in inconsistencies:
            severity = inc.get('severity', 'low')
            if severity == RiskLevel.CRITICAL.value:
                score += 20
            elif severity == RiskLevel.HIGH.value:
                score += 12
            elif severity == RiskLevel.MEDIUM.value:
                score += 6
            else:
                score += 2
        
        # Normalize to 0-100
        score = min(100, score)
        
        # Determine risk level
        if score >= 70:
            risk_level = RiskLevel.CRITICAL
        elif score >= 50:
            risk_level = RiskLevel.HIGH
        elif score >= 30:
            risk_level = RiskLevel.MEDIUM
        elif score >= 10:
            risk_level = RiskLevel.LOW
        else:
            risk_level = RiskLevel.CLEAR
        
        return score, risk_level


class RiskAnalyzer:
    """
    Main risk analysis coordinator.
    Combines all risk detection components to provide comprehensive risk assessment.
    """
    
    def __init__(self):
        """Initialize risk analyzer."""
        self.conflict_detector = ConflictDetector()
        self.inconsistency_analyzer = InconsistencyAnalyzer()
        self.red_flag_detector = RedFlagDetector()
        self.risk_scorer = RiskScorer()
    
    def analyze_risk(self, extracted_data: Dict[str, Any], 
                    analysis_text: str = "",
                    subject: str = "Unknown") -> RiskAssessment:
        """
        Perform comprehensive risk analysis.
        
        Args:
            extracted_data: Data from fact extraction
            analysis_text: Analysis text to scan
            subject: Subject of the analysis (person, company, etc.)
            
        Returns:
            Complete risk assessment
        """
        # Detect conflicts
        facts = self._extract_facts(extracted_data)
        conflicts = self.conflict_detector.detect_conflicts(facts)
        
        # Analyze inconsistencies
        biographical = extracted_data.get('biographical', {})
        timeline_issues = self.inconsistency_analyzer.analyze_timeline(biographical)
        
        financial = extracted_data.get('financial_connections', [])
        financial_patterns = self.inconsistency_analyzer.analyze_financial_patterns(financial)
        
        all_inconsistencies = timeline_issues + financial_patterns
        
        # Detect red flags
        red_flags = self.red_flag_detector.detect_red_flags(extracted_data, analysis_text)
        
        # Calculate risk score
        risk_score, risk_level = self.risk_scorer.calculate_risk_score(
            red_flags, conflicts, all_inconsistencies
        )
        
        # Generate recommendations
        recommendations = self._generate_recommendations(
            red_flags, conflicts, all_inconsistencies, risk_level
        )
        
        # Count verified vs conflicting facts
        verified_count = sum(1 for f in facts if f.get('verified', False))
        conflicting_count = len(conflicts)
        
        # Identify missing critical info
        missing_info = self._identify_missing_critical_info(extracted_data)
        
        return RiskAssessment(
            subject=subject,
            overall_risk_level=risk_level,
            risk_score=risk_score,
            red_flags=red_flags,
            inconsistencies=all_inconsistencies,
            verified_facts=verified_count,
            conflicting_facts=conflicting_count,
            missing_critical_info=missing_info,
            recommendations=recommendations
        )
    
    def _extract_facts(self, extracted_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract facts from extracted data for analysis."""
        # This would pull from the VerifiedFact objects if using extraction module
        # For now, return empty list or mock data
        return []
    
    def _identify_missing_critical_info(self, extracted_data: Dict[str, Any]) -> List[str]:
        """Identify missing critical information."""
        missing = []
        
        biographical = extracted_data.get('biographical', {})
        
        if not biographical.get('name'):
            missing.append("Subject name not identified")
        
        if not biographical.get('birth_date'):
            missing.append("Birth date not found")
        
        if not biographical.get('occupations'):
            missing.append("Professional background not available")
        
        if not extracted_data.get('financial_connections'):
            missing.append("No financial connections identified")
        
        return missing
    
    def _generate_recommendations(self, red_flags: List[RedFlag],
                                 conflicts: List[Dict[str, Any]],
                                 inconsistencies: List[Dict[str, Any]],
                                 risk_level: RiskLevel) -> List[str]:
        """Generate recommendations based on findings."""
        recommendations = []
        
        if risk_level == RiskLevel.CRITICAL:
            recommendations.append("⚠️ CRITICAL: Immediate verification required before proceeding")
            recommendations.append("Conduct thorough background check from independent sources")
        
        if risk_level in [RiskLevel.CRITICAL, RiskLevel.HIGH]:
            recommendations.append("Verify all facts with primary sources")
            recommendations.append("Cross-reference information with official records")
        
        if conflicts:
            recommendations.append(f"Resolve {len(conflicts)} conflicting information points")
        
        if inconsistencies:
            recommendations.append(f"Investigate {len(inconsistencies)} identified inconsistencies")
        
        if any(flag.flag_type == RedFlagType.FINANCIAL for flag in red_flags):
            recommendations.append("Conduct detailed financial due diligence")
        
        if any(flag.flag_type == RedFlagType.MISSING_INFO for flag in red_flags):
            recommendations.append("Gather additional information to complete the profile")
        
        if not recommendations:
            recommendations.append("✅ No significant risks detected - proceed with standard protocols")
        
        return recommendations


# Convenience function
def create_risk_analyzer() -> RiskAnalyzer:
    """Create and return a RiskAnalyzer instance."""
    return RiskAnalyzer()
