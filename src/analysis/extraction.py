"""
Entity Extraction and Fact Verification Module
Phase 11: Deep fact extraction with NER, structured data, and verification.
"""

from typing import List, Dict, Any, Optional, Set
from dataclasses import dataclass, field
from datetime import datetime
from collections import defaultdict
import re
import json

# SpaCy will be imported conditionally
try:
    import spacy
    from spacy.tokens import Doc
    SPACY_AVAILABLE = True
except ImportError:
    SPACY_AVAILABLE = False
    spacy = None
    Doc = None

try:
    import dateparser
    DATEPARSER_AVAILABLE = True
except ImportError:
    DATEPARSER_AVAILABLE = False
    dateparser = None


@dataclass
class Entity:
    """Represents an extracted entity with metadata."""
    text: str
    label: str  # PERSON, ORG, GPE, DATE, MONEY, etc.
    start_char: int
    end_char: int
    confidence: float = 1.0
    source_url: Optional[str] = None
    context: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert entity to dictionary."""
        return {
            'text': self.text,
            'label': self.label,
            'start_char': self.start_char,
            'end_char': self.end_char,
            'confidence': self.confidence,
            'source_url': self.source_url,
            'context': self.context
        }


@dataclass
class BiographicalData:
    """Structured biographical information."""
    name: Optional[str] = None
    birth_date: Optional[str] = None
    birth_place: Optional[str] = None
    death_date: Optional[str] = None
    nationality: List[str] = field(default_factory=list)
    education: List[Dict[str, str]] = field(default_factory=list)
    occupations: List[str] = field(default_factory=list)
    notable_achievements: List[str] = field(default_factory=list)
    sources: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'name': self.name,
            'birth_date': self.birth_date,
            'birth_place': self.birth_place,
            'death_date': self.death_date,
            'nationality': self.nationality,
            'education': self.education,
            'occupations': self.occupations,
            'notable_achievements': self.notable_achievements,
            'sources': self.sources
        }


@dataclass
class ProfessionalHistory:
    """Professional career information."""
    positions: List[Dict[str, Any]] = field(default_factory=list)
    organizations: List[str] = field(default_factory=list)
    skills: List[str] = field(default_factory=list)
    certifications: List[str] = field(default_factory=list)
    publications: List[str] = field(default_factory=list)
    sources: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'positions': self.positions,
            'organizations': self.organizations,
            'skills': self.skills,
            'certifications': self.certifications,
            'publications': self.publications,
            'sources': self.sources
        }


@dataclass
class FinancialConnection:
    """Financial relationship or transaction information."""
    entity_name: str
    connection_type: str  # investor, shareholder, board_member, etc.
    amount: Optional[str] = None
    date: Optional[str] = None
    description: Optional[str] = None
    confidence: float = 0.5
    sources: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'entity_name': self.entity_name,
            'connection_type': self.connection_type,
            'amount': self.amount,
            'date': self.date,
            'description': self.description,
            'confidence': self.confidence,
            'sources': self.sources
        }


@dataclass
class VerifiedFact:
    """A fact with verification metadata."""
    fact: str
    category: str  # biographical, professional, financial, behavioral
    confidence: float
    supporting_sources: List[str] = field(default_factory=list)
    conflicting_sources: List[str] = field(default_factory=list)
    verified: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'fact': self.fact,
            'category': self.category,
            'confidence': self.confidence,
            'supporting_sources': self.supporting_sources,
            'conflicting_sources': self.conflicting_sources,
            'verified': self.verified
        }


class EntityExtractor:
    """Extracts named entities from text using spaCy."""
    
    def __init__(self):
        """Initialize the entity extractor."""
        self.nlp = None
        self._initialize_spacy()
    
    def _initialize_spacy(self):
        """Initialize spaCy model."""
        if not SPACY_AVAILABLE:
            print("⚠️  spaCy not available. Entity extraction disabled.")
            print("   Install with: pip install spacy && python -m spacy download en_core_web_sm")
            return
        
        try:
            # Try to load the model
            self.nlp = spacy.load("en_core_web_sm")
            print("✅ Entity extractor: spaCy model loaded")
        except OSError:
            print("⚠️  spaCy model not found. Install with:")
            print("   python -m spacy download en_core_web_sm")
            self.nlp = None
    
    def extract_entities(self, text: str, source_url: Optional[str] = None) -> List[Entity]:
        """
        Extract named entities from text.
        
        Args:
            text: Text to extract entities from
            source_url: URL of the source (for metadata)
            
        Returns:
            List of extracted entities
        """
        if not self.nlp:
            return []
        
        entities = []
        doc = self.nlp(text)
        
        for ent in doc.ents:
            # Get context (surrounding text)
            start = max(0, ent.start_char - 50)
            end = min(len(text), ent.end_char + 50)
            context = text[start:end]
            
            entity = Entity(
                text=ent.text,
                label=ent.label_,
                start_char=ent.start_char,
                end_char=ent.end_char,
                confidence=1.0,  # spaCy doesn't provide confidence scores directly
                source_url=source_url,
                context=context
            )
            entities.append(entity)
        
        return entities
    
    def extract_by_type(self, text: str, entity_types: List[str], 
                        source_url: Optional[str] = None) -> List[Entity]:
        """
        Extract entities of specific types.
        
        Args:
            text: Text to extract from
            entity_types: List of entity types (PERSON, ORG, GPE, etc.)
            source_url: Source URL
            
        Returns:
            Filtered list of entities
        """
        all_entities = self.extract_entities(text, source_url)
        return [e for e in all_entities if e.label in entity_types]
    
    def extract_people(self, text: str, source_url: Optional[str] = None) -> List[Entity]:
        """Extract person names."""
        return self.extract_by_type(text, ['PERSON'], source_url)
    
    def extract_organizations(self, text: str, source_url: Optional[str] = None) -> List[Entity]:
        """Extract organization names."""
        return self.extract_by_type(text, ['ORG'], source_url)
    
    def extract_locations(self, text: str, source_url: Optional[str] = None) -> List[Entity]:
        """Extract locations."""
        return self.extract_by_type(text, ['GPE', 'LOC'], source_url)
    
    def extract_dates(self, text: str, source_url: Optional[str] = None) -> List[Entity]:
        """Extract dates."""
        return self.extract_by_type(text, ['DATE'], source_url)
    
    def extract_financial(self, text: str, source_url: Optional[str] = None) -> List[Entity]:
        """Extract financial entities."""
        return self.extract_by_type(text, ['MONEY', 'PERCENT', 'QUANTITY'], source_url)


class BiographicalExtractor:
    """Extracts biographical information using patterns and NLP."""
    
    def __init__(self, entity_extractor: EntityExtractor):
        """Initialize with entity extractor."""
        self.entity_extractor = entity_extractor
        
        # Patterns for biographical information
        self.birth_patterns = [
            r'born (?:on |in )?(\d{1,2}[\/\-]\d{1,2}[\/\-]\d{2,4}|\w+ \d{1,2},? \d{4})',
            r'birth date[:\s]+(\d{1,2}[\/\-]\d{1,2}[\/\-]\d{2,4}|\w+ \d{1,2},? \d{4})',
            r'(\d{4})\s*[-–]\s*(?:present|\d{4})',  # Birth year in range
        ]
        
        self.education_patterns = [
            r'(?:graduated|degree|studied|attended)\s+(?:from\s+)?([A-Z][^,\.]+(?:University|College|Institute))',
            r'(?:PhD|Masters?|Bachelor\'?s?|B\.?[AS]\.?|M\.?[AS]\.?|Ph\.?D\.?)\s+(?:in\s+)?([^,\.]+)',
        ]
        
        self.occupation_patterns = [
            r'(?:work(?:s|ed|ing)?|serve[sd]?|position)\s+(?:as\s+)?(?:a\s+)?([^,\.]+(?:officer|director|manager|engineer|scientist|professor))',
            r'(?:is|was)\s+(?:a\s+)?([^,\.]+(?:CEO|CTO|CFO|president|founder))',
        ]
    
    def extract_biographical_data(self, text: str, source_url: Optional[str] = None) -> BiographicalData:
        """
        Extract biographical information from text.
        
        Args:
            text: Text to extract from
            source_url: Source URL
            
        Returns:
            BiographicalData object
        """
        bio = BiographicalData()
        
        if source_url:
            bio.sources.append(source_url)
        
        # Extract person names
        people = self.entity_extractor.extract_people(text, source_url)
        if people:
            # Assume first mentioned person is the subject
            bio.name = people[0].text
        
        # Extract birth date
        for pattern in self.birth_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                bio.birth_date = match.group(1)
                break
            if bio.birth_date:
                break
        
        # Extract locations (potential birthplace)
        locations = self.entity_extractor.extract_locations(text, source_url)
        if locations:
            bio.birth_place = locations[0].text
            bio.nationality = [loc.text for loc in locations[:3]]
        
        # Extract education
        for pattern in self.education_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                edu_info = {'institution': match.group(1).strip()}
                bio.education.append(edu_info)
        
        # Extract occupations
        for pattern in self.occupation_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                occupation = match.group(1).strip()
                if occupation not in bio.occupations:
                    bio.occupations.append(occupation)
        
        # Extract organizations (employers)
        orgs = self.entity_extractor.extract_organizations(text, source_url)
        for org in orgs:
            if org.text not in [e.get('institution', '') for e in bio.education]:
                # Likely an employer, not educational institution
                if org.text not in bio.occupations:
                    bio.occupations.append(f"Associated with {org.text}")
        
        return bio


class FinancialExtractor:
    """Extracts financial connections and relationships."""
    
    def __init__(self, entity_extractor: EntityExtractor):
        """Initialize with entity extractor."""
        self.entity_extractor = entity_extractor
        
        # Financial connection patterns
        self.investment_patterns = [
            r'invested\s+\$?([\d,\.]+(?:\s*(?:million|billion|thousand))?)\s+(?:in\s+)?([^,\.]+)',
            r'([^,\.]+)\s+(?:raised|secured)\s+\$?([\d,\.]+(?:\s*(?:million|billion|thousand))?)',
        ]
        
        self.position_patterns = [
            r'([^,\.]+)\s+(?:serves?|served|appointed)\s+(?:as\s+)?(?:board member|director|investor|shareholder)',
            r'(?:board member|director|investor|shareholder)\s+(?:of|at|in)\s+([^,\.]+)',
        ]
    
    def extract_financial_connections(self, text: str, source_url: Optional[str] = None) -> List[FinancialConnection]:
        """
        Extract financial connections from text.
        
        Args:
            text: Text to extract from
            source_url: Source URL
            
        Returns:
            List of financial connections
        """
        connections = []
        sources = [source_url] if source_url else []
        
        # Extract investment information
        for pattern in self.investment_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                connection = FinancialConnection(
                    entity_name=match.group(2).strip() if len(match.groups()) > 1 else "Unknown",
                    connection_type="investment",
                    amount=match.group(1).strip(),
                    confidence=0.7,
                    sources=sources.copy()
                )
                connections.append(connection)
        
        # Extract board positions and shareholdings
        for pattern in self.position_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                entity_name = match.group(1).strip()
                connection = FinancialConnection(
                    entity_name=entity_name,
                    connection_type="board_position",
                    confidence=0.6,
                    sources=sources.copy()
                )
                connections.append(connection)
        
        # Extract monetary amounts as potential financial data
        money_entities = self.entity_extractor.extract_financial(text, source_url)
        for money in money_entities:
            if money.label == 'MONEY':
                connection = FinancialConnection(
                    entity_name="Financial transaction",
                    connection_type="monetary_value",
                    amount=money.text,
                    confidence=0.5,
                    sources=sources.copy(),
                    description=money.context
                )
                connections.append(connection)
        
        return connections


class FactVerifier:
    """Verifies facts across multiple sources."""
    
    def __init__(self):
        """Initialize fact verifier."""
        self.facts_db: Dict[str, List[VerifiedFact]] = defaultdict(list)
    
    def add_fact(self, fact: str, category: str, source_url: str, confidence: float = 0.5):
        """
        Add a fact from a source.
        
        Args:
            fact: The fact statement
            category: Category (biographical, professional, financial, behavioral)
            source_url: Source URL
            confidence: Initial confidence score
        """
        # Normalize fact
        fact_normalized = fact.lower().strip()
        
        # Check if fact already exists
        existing_fact = None
        for verified_fact in self.facts_db[category]:
            if self._is_similar(verified_fact.fact.lower(), fact_normalized):
                existing_fact = verified_fact
                break
        
        if existing_fact:
            # Increment confidence and add source
            existing_fact.supporting_sources.append(source_url)
            existing_fact.confidence = min(1.0, existing_fact.confidence + 0.2)
            if len(existing_fact.supporting_sources) >= 2:
                existing_fact.verified = True
        else:
            # Create new fact
            new_fact = VerifiedFact(
                fact=fact,
                category=category,
                confidence=confidence,
                supporting_sources=[source_url]
            )
            self.facts_db[category].append(new_fact)
    
    def _is_similar(self, fact1: str, fact2: str, threshold: float = 0.8) -> bool:
        """
        Check if two facts are similar.
        
        Simple implementation based on word overlap.
        In production, use more sophisticated similarity metrics.
        """
        words1 = set(fact1.split())
        words2 = set(fact2.split())
        
        if not words1 or not words2:
            return False
        
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        
        similarity = len(intersection) / len(union)
        return similarity >= threshold
    
    def get_verified_facts(self, category: Optional[str] = None, min_confidence: float = 0.5) -> List[VerifiedFact]:
        """
        Get verified facts.
        
        Args:
            category: Filter by category (optional)
            min_confidence: Minimum confidence threshold
            
        Returns:
            List of verified facts
        """
        facts = []
        
        if category:
            facts = self.facts_db.get(category, [])
        else:
            for cat_facts in self.facts_db.values():
                facts.extend(cat_facts)
        
        return [f for f in facts if f.confidence >= min_confidence]
    
    def get_all_facts(self) -> Dict[str, List[VerifiedFact]]:
        """Get all facts organized by category."""
        return dict(self.facts_db)


class DeepFactExtractor:
    """
    Main class for deep fact extraction.
    Coordinates entity extraction, biographical data, professional history,
    financial connections, and fact verification.
    """
    
    def __init__(self):
        """Initialize the deep fact extractor."""
        self.entity_extractor = EntityExtractor()
        self.biographical_extractor = BiographicalExtractor(self.entity_extractor)
        self.financial_extractor = FinancialExtractor(self.entity_extractor)
        self.fact_verifier = FactVerifier()
        
        self.is_available = SPACY_AVAILABLE
    
    def extract_from_text(self, text: str, source_url: Optional[str] = None) -> Dict[str, Any]:
        """
        Perform comprehensive fact extraction from text.
        
        Args:
            text: Text to extract from
            source_url: Source URL
            
        Returns:
            Dictionary with all extracted information
        """
        if not self.is_available:
            return {
                'error': 'spaCy not available',
                'message': 'Install spaCy to enable fact extraction'
            }
        
        # Extract entities
        entities = self.entity_extractor.extract_entities(text, source_url)
        
        # Extract biographical data
        biographical = self.biographical_extractor.extract_biographical_data(text, source_url)
        
        # Extract financial connections
        financial = self.financial_extractor.extract_financial_connections(text, source_url)
        
        # Extract entities by type
        people = self.entity_extractor.extract_people(text, source_url)
        organizations = self.entity_extractor.extract_organizations(text, source_url)
        locations = self.entity_extractor.extract_locations(text, source_url)
        dates = self.entity_extractor.extract_dates(text, source_url)
        
        return {
            'entities': {
                'all': [e.to_dict() for e in entities],
                'people': [e.to_dict() for e in people],
                'organizations': [e.to_dict() for e in organizations],
                'locations': [e.to_dict() for e in locations],
                'dates': [e.to_dict() for e in dates],
                'total_count': len(entities)
            },
            'biographical': biographical.to_dict(),
            'financial_connections': [f.to_dict() for f in financial],
            'source_url': source_url
        }
    
    def extract_from_sources(self, sources: List[Dict[str, str]]) -> Dict[str, Any]:
        """
        Extract facts from multiple sources.
        
        Args:
            sources: List of sources with 'content' and 'url'
            
        Returns:
            Aggregated extraction results
        """
        all_extractions = []
        
        for source in sources:
            content = source.get('content', '')
            url = source.get('url', '')
            
            if content:
                extraction = self.extract_from_text(content, url)
                all_extractions.append(extraction)
        
        # Aggregate results
        return self._aggregate_extractions(all_extractions)
    
    def _aggregate_extractions(self, extractions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Aggregate multiple extraction results.
        
        Args:
            extractions: List of extraction results
            
        Returns:
            Aggregated results
        """
        aggregated = {
            'total_sources': len(extractions),
            'entities': {
                'all': [],
                'people': [],
                'organizations': [],
                'locations': [],
                'dates': []
            },
            'biographical': [],
            'financial_connections': []
        }
        
        # Collect all entities and data
        for extraction in extractions:
            if 'error' in extraction:
                continue
            
            # Entities
            for key in ['all', 'people', 'organizations', 'locations', 'dates']:
                aggregated['entities'][key].extend(
                    extraction.get('entities', {}).get(key, [])
                )
            
            # Biographical
            bio = extraction.get('biographical', {})
            if bio.get('name'):
                aggregated['biographical'].append(bio)
            
            # Financial
            aggregated['financial_connections'].extend(
                extraction.get('financial_connections', [])
            )
        
        # Deduplicate entities
        for key in aggregated['entities']:
            if key != 'total_count':
                aggregated['entities'][key] = self._deduplicate_entities(
                    aggregated['entities'][key]
                )
        
        aggregated['entities']['total_count'] = len(aggregated['entities']['all'])
        
        return aggregated
    
    def _deduplicate_entities(self, entities: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Remove duplicate entities based on text and label."""
        seen = set()
        unique = []
        
        for entity in entities:
            key = (entity.get('text', '').lower(), entity.get('label', ''))
            if key not in seen:
                seen.add(key)
                unique.append(entity)
        
        return unique


# Convenience function
def create_fact_extractor() -> DeepFactExtractor:
    """Create and return a DeepFactExtractor instance."""
    return DeepFactExtractor()
