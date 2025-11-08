"""
Connection Mapping Node for LangGraph Workflow
Builds relationship graphs from extracted entities and traces connections.
"""

from typing import Dict, Any
import logging
from src.analysis.relationship_graph import (
    ConnectionGraph,
    create_graph_from_extraction,
    RelationshipType,
    EntityType
)

logger = logging.getLogger(__name__)


class ConnectionMappingNode:
    """
    LangGraph node for building and analyzing entity relationship graphs.
    
    Takes extraction data and builds a knowledge graph showing:
    - Entity relationships
    - Multi-hop connections
    - Network neighborhoods
    - Connection paths between entities
    """
    
    def __init__(self):
        """Initialize connection mapping node."""
        self.graph = ConnectionGraph()
        logger.info("Connection mapping node initialized")
    
    def __call__(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute connection mapping on current state.
        
        Args:
            state: Current agent state with extraction data
            
        Returns:
            Updated state with relationship graph
        """
        logger.info("=== Connection Mapping Node ===")
        
        # Check if connection mapping is enabled
        if not state.get('enable_connection_mapping', False):
            logger.info("Connection mapping disabled - skipping")
            return state
        
        try:
            # Get aggregated extraction data
            extracted_data = state.get('aggregated_extraction', {})
            
            if not extracted_data:
                logger.warning("No extraction data available for connection mapping")
                return {
                    **state,
                    'relationship_graph': None,
                    'connection_error': "No extraction data available"
                }
            
            # Build relationship graph
            logger.info("Building relationship graph from extracted entities...")
            graph = create_graph_from_extraction(extracted_data)
            
            # Log graph statistics
            stats = graph.get_statistics()
            logger.info(f"Graph built: {stats['total_entities']} entities, "
                       f"{stats['total_relationships']} relationships")
            logger.info(f"Entity types: {stats['entities_by_type']}")
            logger.info(f"Relationship types: {stats['relationships_by_type']}")
            
            # Analyze key connections
            connection_summary = self._analyze_connections(graph, extracted_data)
            
            # Update state
            return {
                **state,
                'relationship_graph': graph.to_dict(),
                'connection_summary': connection_summary,
                'connection_error': None
            }
            
        except Exception as e:
            logger.error(f"Connection mapping error: {e}", exc_info=True)
            return {
                **state,
                'relationship_graph': None,
                'connection_error': str(e)
            }
    
    def _analyze_connections(self, graph: ConnectionGraph,
                           extracted_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze key connections in the graph.
        
        Args:
            graph: Relationship graph
            extracted_data: Extraction data
            
        Returns:
            Connection analysis summary
        """
        summary = {
            'key_entities': [],
            'important_relationships': [],
            'connection_clusters': [],
            'isolated_entities': []
        }
        
        # Find key entities (most connected)
        entity_connections = {}
        for entity_id, node in graph.nodes.items():
            conn_count = len(graph.get_direct_connections(entity_id, direction='both'))
            entity_connections[entity_id] = conn_count
        
        # Top 5 most connected entities
        top_entities = sorted(entity_connections.items(), key=lambda x: x[1], reverse=True)[:5]
        for entity_id, conn_count in top_entities:
            node = graph.get_entity(entity_id)
            if node:
                summary['key_entities'].append({
                    'name': node.name,
                    'type': node.entity_type.value,
                    'connection_count': conn_count,
                    'confidence': node.confidence
                })
        
        # Find important relationships (high confidence + weight)
        for edge in graph.edges:
            importance = edge.confidence * edge.weight
            if importance > 0.6:
                source_node = graph.get_entity(edge.source_id)
                target_node = graph.get_entity(edge.target_id)
                if source_node and target_node:
                    summary['important_relationships'].append({
                        'source': source_node.name,
                        'target': target_node.name,
                        'type': edge.relationship_type.value,
                        'importance': importance,
                        'confidence': edge.confidence
                    })
        
        # Find isolated entities (no connections)
        for entity_id, node in graph.nodes.items():
            if entity_connections.get(entity_id, 0) == 0:
                summary['isolated_entities'].append({
                    'name': node.name,
                    'type': node.entity_type.value
                })
        
        return summary
    
    def trace_connections(self, graph: ConnectionGraph,
                         entity1_name: str, entity2_name: str,
                         max_hops: int = 4) -> Dict[str, Any]:
        """
        Trace connections between two entities.
        
        Args:
            graph: Relationship graph
            entity1_name: First entity name
            entity2_name: Second entity name
            max_hops: Maximum path length
            
        Returns:
            Connection paths and analysis
        """
        # Find entities by name
        entities1 = graph.find_entities_by_name(entity1_name)
        entities2 = graph.find_entities_by_name(entity2_name)
        
        if not entities1 or not entities2:
            return {
                'found': False,
                'message': 'One or both entities not found in graph'
            }
        
        # Use first matches
        entity1 = entities1[0]
        entity2 = entities2[0]
        
        # Find all paths
        paths = graph.find_all_paths(
            entity1.entity_id,
            entity2.entity_id,
            max_hops=max_hops
        )
        
        if not paths:
            return {
                'found': False,
                'entity1': entity1.name,
                'entity2': entity2.name,
                'message': f'No connection found within {max_hops} hops'
            }
        
        # Format paths
        formatted_paths = []
        for path in paths:
            path_entities = []
            for entity_id in path.path:
                node = graph.get_entity(entity_id)
                if node:
                    path_entities.append({
                        'name': node.name,
                        'type': node.entity_type.value
                    })
            
            path_relationships = []
            for rel in path.relationships:
                path_relationships.append({
                    'type': rel.relationship_type.value,
                    'confidence': rel.confidence
                })
            
            formatted_paths.append({
                'entities': path_entities,
                'relationships': path_relationships,
                'hops': path.hop_count,
                'confidence': path.path_confidence
            })
        
        return {
            'found': True,
            'entity1': entity1.name,
            'entity2': entity2.name,
            'path_count': len(paths),
            'paths': formatted_paths,
            'shortest_path_hops': min(p.hop_count for p in paths),
            'highest_confidence': max(p.path_confidence for p in paths)
        }


def create_connection_node() -> ConnectionMappingNode:
    """Create and return a ConnectionMappingNode instance."""
    return ConnectionMappingNode()
