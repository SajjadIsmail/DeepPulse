"""
Relationship Graph and Connection Mapping Module
Phase 13: Traces relationships between entities, organizations, and events.

Builds a knowledge graph from extracted entities and their connections,
enabling multi-hop relationship queries and network analysis.
"""

from typing import List, Dict, Any, Optional, Set, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from collections import defaultdict, deque
from enum import Enum


class RelationshipType(str, Enum):
    """Types of relationships between entities."""
    WORKS_AT = "works_at"                   # Person → Organization
    FOUNDED = "founded"                     # Person → Organization
    INVESTED_IN = "invested_in"             # Person/Org → Organization
    BOARD_MEMBER = "board_member_of"        # Person → Organization
    LOCATED_IN = "located_in"               # Person/Org → Location
    PARTNERED_WITH = "partnered_with"       # Org → Org
    ACQUIRED = "acquired"                   # Org → Org
    FUNDED_BY = "funded_by"                 # Org → Person/Org
    EDUCATED_AT = "educated_at"             # Person → Organization
    ASSOCIATED_WITH = "associated_with"     # Generic association
    ATTENDED = "attended"                   # Person → Event
    OCCURRED_AT = "occurred_at"             # Event → Location
    TEMPORAL = "temporal"                   # Time-based connection


class EntityType(str, Enum):
    """Types of entities in the graph."""
    PERSON = "person"
    ORGANIZATION = "organization"
    LOCATION = "location"
    EVENT = "event"
    DATE = "date"
    FINANCIAL = "financial"
    UNKNOWN = "unknown"


@dataclass
class EntityNode:
    """Represents an entity node in the relationship graph."""
    entity_id: str                          # Unique identifier
    entity_type: EntityType                 # Type of entity
    name: str                               # Entity name
    attributes: Dict[str, Any] = field(default_factory=dict)  # Additional attributes
    sources: List[str] = field(default_factory=list)  # Source URLs
    confidence: float = 0.5                 # Confidence score
    first_seen: Optional[str] = None        # First extraction timestamp
    last_updated: Optional[str] = None      # Last update timestamp
    
    def __post_init__(self):
        if not self.first_seen:
            self.first_seen = datetime.utcnow().isoformat()
        self.last_updated = datetime.utcnow().isoformat()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'entity_id': self.entity_id,
            'entity_type': self.entity_type.value,
            'name': self.name,
            'attributes': self.attributes,
            'sources': self.sources,
            'confidence': self.confidence,
            'first_seen': self.first_seen,
            'last_updated': self.last_updated
        }


@dataclass
class RelationshipEdge:
    """Represents a relationship edge between two entities."""
    source_id: str                          # Source entity ID
    target_id: str                          # Target entity ID
    relationship_type: RelationshipType     # Type of relationship
    weight: float = 1.0                     # Relationship strength/importance
    confidence: float = 0.5                 # Confidence in this relationship
    attributes: Dict[str, Any] = field(default_factory=dict)  # Additional data
    sources: List[str] = field(default_factory=list)  # Supporting sources
    timestamp: Optional[str] = None         # When relationship was identified
    
    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.utcnow().isoformat()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'source_id': self.source_id,
            'target_id': self.target_id,
            'relationship_type': self.relationship_type.value,
            'weight': self.weight,
            'confidence': self.confidence,
            'attributes': self.attributes,
            'sources': self.sources,
            'timestamp': self.timestamp
        }


@dataclass
class ConnectionPath:
    """Represents a path between two entities through the graph."""
    start_entity: str                       # Starting entity ID
    end_entity: str                         # Ending entity ID
    path: List[str]                         # List of entity IDs in path
    relationships: List[RelationshipEdge]   # Edges along the path
    total_weight: float = 0.0               # Sum of edge weights
    path_confidence: float = 0.0            # Product of edge confidences
    hop_count: int = 0                      # Number of hops
    
    def __post_init__(self):
        self.hop_count = len(self.path) - 1
        if self.relationships:
            self.total_weight = sum(r.weight for r in self.relationships)
            # Confidence degrades with path length
            confidences = [r.confidence for r in self.relationships]
            self.path_confidence = 1.0
            for conf in confidences:
                self.path_confidence *= conf
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'start_entity': self.start_entity,
            'end_entity': self.end_entity,
            'path': self.path,
            'relationships': [r.to_dict() for r in self.relationships],
            'total_weight': self.total_weight,
            'path_confidence': self.path_confidence,
            'hop_count': self.hop_count
        }


class ConnectionGraph:
    """
    Knowledge graph for entity relationships and connections.
    
    Supports:
    - Multi-hop connection tracing
    - Relationship queries
    - Network analysis
    - Graph visualization data export
    """
    
    def __init__(self):
        """Initialize empty graph."""
        self.nodes: Dict[str, EntityNode] = {}
        self.edges: List[RelationshipEdge] = []
        self.adjacency: Dict[str, List[RelationshipEdge]] = defaultdict(list)
        self.reverse_adjacency: Dict[str, List[RelationshipEdge]] = defaultdict(list)
    
    def add_entity(self, entity_id: str, entity_type: EntityType, name: str,
                   attributes: Optional[Dict[str, Any]] = None,
                   sources: Optional[List[str]] = None,
                   confidence: float = 0.5) -> EntityNode:
        """
        Add or update an entity node.
        
        Args:
            entity_id: Unique identifier
            entity_type: Type of entity
            name: Entity name
            attributes: Additional attributes
            sources: Source URLs
            confidence: Confidence score
            
        Returns:
            EntityNode: Created or updated node
        """
        if entity_id in self.nodes:
            # Update existing node
            node = self.nodes[entity_id]
            node.confidence = max(node.confidence, confidence)
            if sources:
                node.sources.extend([s for s in sources if s not in node.sources])
            if attributes:
                node.attributes.update(attributes)
            node.last_updated = datetime.utcnow().isoformat()
        else:
            # Create new node
            node = EntityNode(
                entity_id=entity_id,
                entity_type=entity_type,
                name=name,
                attributes=attributes or {},
                sources=sources or [],
                confidence=confidence
            )
            self.nodes[entity_id] = node
        
        return node
    
    def add_relationship(self, source_id: str, target_id: str,
                        relationship_type: RelationshipType,
                        weight: float = 1.0,
                        confidence: float = 0.5,
                        attributes: Optional[Dict[str, Any]] = None,
                        sources: Optional[List[str]] = None) -> RelationshipEdge:
        """
        Add a relationship edge between two entities.
        
        Args:
            source_id: Source entity ID
            target_id: Target entity ID
            relationship_type: Type of relationship
            weight: Relationship weight
            confidence: Confidence score
            attributes: Additional attributes
            sources: Supporting sources
            
        Returns:
            RelationshipEdge: Created edge
        """
        # Ensure both entities exist
        if source_id not in self.nodes or target_id not in self.nodes:
            raise ValueError(f"Both entities must exist before creating relationship")
        
        # Create edge
        edge = RelationshipEdge(
            source_id=source_id,
            target_id=target_id,
            relationship_type=relationship_type,
            weight=weight,
            confidence=confidence,
            attributes=attributes or {},
            sources=sources or []
        )
        
        # Add to graph
        self.edges.append(edge)
        self.adjacency[source_id].append(edge)
        self.reverse_adjacency[target_id].append(edge)
        
        return edge
    
    def get_entity(self, entity_id: str) -> Optional[EntityNode]:
        """Get entity by ID."""
        return self.nodes.get(entity_id)
    
    def find_entities_by_name(self, name: str, fuzzy: bool = True) -> List[EntityNode]:
        """
        Find entities by name.
        
        Args:
            name: Entity name to search
            fuzzy: Enable fuzzy matching
            
        Returns:
            List of matching entities
        """
        name_lower = name.lower()
        matches = []
        
        for node in self.nodes.values():
            if fuzzy:
                if name_lower in node.name.lower():
                    matches.append(node)
            else:
                if node.name.lower() == name_lower:
                    matches.append(node)
        
        return matches
    
    def get_direct_connections(self, entity_id: str,
                              relationship_type: Optional[RelationshipType] = None,
                              direction: str = 'outgoing') -> List[Tuple[EntityNode, RelationshipEdge]]:
        """
        Get direct connections for an entity.
        
        Args:
            entity_id: Entity ID
            relationship_type: Filter by relationship type
            direction: 'outgoing', 'incoming', or 'both'
            
        Returns:
            List of (connected_entity, edge) tuples
        """
        connections = []
        
        # Outgoing edges
        if direction in ['outgoing', 'both']:
            edges = self.adjacency.get(entity_id, [])
            if relationship_type:
                edges = [e for e in edges if e.relationship_type == relationship_type]
            
            for edge in edges:
                target_node = self.nodes.get(edge.target_id)
                if target_node:
                    connections.append((target_node, edge))
        
        # Incoming edges
        if direction in ['incoming', 'both']:
            edges = self.reverse_adjacency.get(entity_id, [])
            if relationship_type:
                edges = [e for e in edges if e.relationship_type == relationship_type]
            
            for edge in edges:
                source_node = self.nodes.get(edge.source_id)
                if source_node:
                    connections.append((source_node, edge))
        
        return connections
    
    def find_path(self, start_id: str, end_id: str,
                  max_hops: int = 5,
                  min_confidence: float = 0.3) -> Optional[ConnectionPath]:
        """
        Find shortest path between two entities using BFS.
        
        Args:
            start_id: Starting entity ID
            end_id: Ending entity ID
            max_hops: Maximum path length
            min_confidence: Minimum edge confidence
            
        Returns:
            ConnectionPath if found, None otherwise
        """
        if start_id not in self.nodes or end_id not in self.nodes:
            return None
        
        if start_id == end_id:
            return ConnectionPath(
                start_entity=start_id,
                end_entity=end_id,
                path=[start_id],
                relationships=[]
            )
        
        # BFS with path tracking
        queue = deque([(start_id, [start_id], [])])
        visited = {start_id}
        
        while queue:
            current_id, path, edges = queue.popleft()
            
            # Check hop limit
            if len(path) > max_hops:
                continue
            
            # Explore neighbors
            for edge in self.adjacency.get(current_id, []):
                if edge.confidence < min_confidence:
                    continue
                
                next_id = edge.target_id
                
                # Found target
                if next_id == end_id:
                    return ConnectionPath(
                        start_entity=start_id,
                        end_entity=end_id,
                        path=path + [next_id],
                        relationships=edges + [edge]
                    )
                
                # Continue search
                if next_id not in visited:
                    visited.add(next_id)
                    queue.append((next_id, path + [next_id], edges + [edge]))
        
        return None
    
    def find_all_paths(self, start_id: str, end_id: str,
                      max_hops: int = 4,
                      min_confidence: float = 0.3,
                      max_paths: int = 10) -> List[ConnectionPath]:
        """
        Find multiple paths between entities using DFS.
        
        Args:
            start_id: Starting entity ID
            end_id: Ending entity ID
            max_hops: Maximum path length
            min_confidence: Minimum edge confidence
            max_paths: Maximum number of paths to return
            
        Returns:
            List of connection paths
        """
        if start_id not in self.nodes or end_id not in self.nodes:
            return []
        
        paths = []
        
        def dfs(current_id: str, path: List[str], edges: List[RelationshipEdge], visited: Set[str]):
            if len(paths) >= max_paths:
                return
            
            if len(path) > max_hops:
                return
            
            if current_id == end_id:
                paths.append(ConnectionPath(
                    start_entity=start_id,
                    end_entity=end_id,
                    path=path.copy(),
                    relationships=edges.copy()
                ))
                return
            
            for edge in self.adjacency.get(current_id, []):
                if edge.confidence < min_confidence:
                    continue
                
                next_id = edge.target_id
                if next_id not in visited:
                    visited.add(next_id)
                    dfs(next_id, path + [next_id], edges + [edge], visited)
                    visited.remove(next_id)
        
        dfs(start_id, [start_id], [], {start_id})
        
        # Sort by confidence and return top paths
        paths.sort(key=lambda p: p.path_confidence, reverse=True)
        return paths[:max_paths]
    
    def get_entity_neighborhood(self, entity_id: str,
                               radius: int = 2) -> Dict[str, Any]:
        """
        Get all entities within N hops of a given entity.
        
        Args:
            entity_id: Center entity ID
            radius: Number of hops to explore
            
        Returns:
            Dictionary with nodes and edges in neighborhood
        """
        if entity_id not in self.nodes:
            return {'nodes': [], 'edges': []}
        
        neighborhood_nodes = {entity_id}
        neighborhood_edges = []
        
        current_layer = {entity_id}
        
        for _ in range(radius):
            next_layer = set()
            
            for node_id in current_layer:
                # Outgoing edges
                for edge in self.adjacency.get(node_id, []):
                    neighborhood_edges.append(edge)
                    neighborhood_nodes.add(edge.target_id)
                    next_layer.add(edge.target_id)
                
                # Incoming edges
                for edge in self.reverse_adjacency.get(node_id, []):
                    neighborhood_edges.append(edge)
                    neighborhood_nodes.add(edge.source_id)
                    next_layer.add(edge.source_id)
            
            current_layer = next_layer
        
        return {
            'nodes': [self.nodes[nid].to_dict() for nid in neighborhood_nodes],
            'edges': [e.to_dict() for e in neighborhood_edges],
            'center': entity_id,
            'radius': radius,
            'node_count': len(neighborhood_nodes),
            'edge_count': len(neighborhood_edges)
        }
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get graph statistics."""
        entity_counts = defaultdict(int)
        for node in self.nodes.values():
            entity_counts[node.entity_type.value] += 1
        
        relationship_counts = defaultdict(int)
        for edge in self.edges:
            relationship_counts[edge.relationship_type.value] += 1
        
        return {
            'total_entities': len(self.nodes),
            'total_relationships': len(self.edges),
            'entities_by_type': dict(entity_counts),
            'relationships_by_type': dict(relationship_counts),
            'average_connections': len(self.edges) / len(self.nodes) if self.nodes else 0
        }
    
    def to_dict(self) -> Dict[str, Any]:
        """Export entire graph as dictionary."""
        return {
            'nodes': [node.to_dict() for node in self.nodes.values()],
            'edges': [edge.to_dict() for edge in self.edges],
            'statistics': self.get_statistics()
        }
    
    def export_for_visualization(self, format: str = 'cytoscape') -> Dict[str, Any]:
        """
        Export graph in format suitable for visualization.
        
        Args:
            format: 'cytoscape', 'd3', or 'networkx'
            
        Returns:
            Formatted graph data
        """
        if format == 'cytoscape':
            # Cytoscape.js format
            elements = []
            
            # Nodes
            for node in self.nodes.values():
                elements.append({
                    'data': {
                        'id': node.entity_id,
                        'label': node.name,
                        'type': node.entity_type.value,
                        'confidence': node.confidence
                    },
                    'classes': node.entity_type.value
                })
            
            # Edges
            for i, edge in enumerate(self.edges):
                elements.append({
                    'data': {
                        'id': f'edge_{i}',
                        'source': edge.source_id,
                        'target': edge.target_id,
                        'label': edge.relationship_type.value,
                        'weight': edge.weight,
                        'confidence': edge.confidence
                    },
                    'classes': edge.relationship_type.value
                })
            
            return {'elements': elements}
        
        elif format == 'd3':
            # D3.js force-directed graph format
            nodes = [
                {
                    'id': node.entity_id,
                    'name': node.name,
                    'type': node.entity_type.value,
                    'confidence': node.confidence,
                    'group': hash(node.entity_type.value) % 10
                }
                for node in self.nodes.values()
            ]
            
            links = [
                {
                    'source': edge.source_id,
                    'target': edge.target_id,
                    'type': edge.relationship_type.value,
                    'value': edge.weight,
                    'confidence': edge.confidence
                }
                for edge in self.edges
            ]
            
            return {'nodes': nodes, 'links': links}
        
        else:  # Default to simple format
            return self.to_dict()


def create_graph_from_extraction(extraction_data: Dict[str, Any]) -> ConnectionGraph:
    """
    Build relationship graph from extraction data.
    
    Args:
        extraction_data: Data from DeepFactExtractor
        
    Returns:
        ConnectionGraph with entities and relationships
    """
    graph = ConnectionGraph()
    
    # Add entities
    entities = extraction_data.get('entities', {})
    
    # Add people
    for person_data in entities.get('people', []):
        entity_id = f"person_{person_data['text'].replace(' ', '_').lower()}"
        graph.add_entity(
            entity_id=entity_id,
            entity_type=EntityType.PERSON,
            name=person_data['text'],
            sources=person_data.get('sources', []),
            confidence=person_data.get('confidence', 0.7)
        )
    
    # Add organizations
    for org_data in entities.get('organizations', []):
        entity_id = f"org_{org_data['text'].replace(' ', '_').lower()}"
        graph.add_entity(
            entity_id=entity_id,
            entity_type=EntityType.ORGANIZATION,
            name=org_data['text'],
            sources=org_data.get('sources', []),
            confidence=org_data.get('confidence', 0.7)
        )
    
    # Add locations
    for loc_data in entities.get('locations', []):
        entity_id = f"loc_{loc_data['text'].replace(' ', '_').lower()}"
        graph.add_entity(
            entity_id=entity_id,
            entity_type=EntityType.LOCATION,
            name=loc_data['text'],
            sources=loc_data.get('sources', []),
            confidence=loc_data.get('confidence', 0.7)
        )
    
    # Add relationships from biographical data
    biographical = extraction_data.get('biographical', {})
    person_name = biographical.get('name')
    
    if person_name:
        person_id = f"person_{person_name.replace(' ', '_').lower()}"
        
        # Education relationships
        for edu in biographical.get('education', []):
            institution = edu.get('institution')
            if institution:
                inst_id = f"org_{institution.replace(' ', '_').lower()}"
                
                # Ensure institution node exists
                if inst_id not in graph.nodes:
                    graph.add_entity(inst_id, EntityType.ORGANIZATION, institution)
                
                # Add educated_at relationship
                if person_id in graph.nodes:
                    graph.add_relationship(
                        person_id, inst_id,
                        RelationshipType.EDUCATED_AT,
                        confidence=0.8
                    )
        
        # Location relationships
        birth_place = biographical.get('birth_place')
        if birth_place:
            loc_id = f"loc_{birth_place.replace(' ', '_').lower()}"
            if loc_id not in graph.nodes:
                graph.add_entity(loc_id, EntityType.LOCATION, birth_place)
            if person_id in graph.nodes and loc_id in graph.nodes:
                graph.add_relationship(
                    person_id, loc_id,
                    RelationshipType.LOCATED_IN,
                    confidence=0.7,
                    attributes={'relationship': 'born_in'}
                )
    
    # Add financial relationships
    for financial in extraction_data.get('financial_connections', []):
        entity_name = financial.get('entity_name')
        conn_type = financial.get('connection_type')
        
        if not entity_name or not person_name:
            continue
        
        person_id = f"person_{person_name.replace(' ', '_').lower()}"
        entity_id = f"org_{entity_name.replace(' ', '_').lower()}"
        
        # Ensure entity exists
        if entity_id not in graph.nodes:
            graph.add_entity(
                entity_id,
                EntityType.ORGANIZATION,
                entity_name,
                confidence=financial.get('confidence', 0.5)
            )
        
        # Map connection type to relationship type
        rel_type_map = {
            'investment': RelationshipType.INVESTED_IN,
            'board_position': RelationshipType.BOARD_MEMBER,
            'shareholder': RelationshipType.INVESTED_IN,
            'founder': RelationshipType.FOUNDED
        }
        
        rel_type = rel_type_map.get(conn_type, RelationshipType.ASSOCIATED_WITH)
        
        if person_id in graph.nodes and entity_id in graph.nodes:
            graph.add_relationship(
                person_id, entity_id,
                rel_type,
                confidence=financial.get('confidence', 0.5),
                attributes={'amount': financial.get('amount')}
            )
    
    return graph
