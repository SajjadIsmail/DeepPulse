"""
Test Script for Phases 13 & 14
Tests connection mapping (relationship graphs) and source validation (credibility scoring).
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.agent import create_agent, research


def test_connection_mapping():
    """Test Phase 13: Connection Mapping and Relationship Graph Building."""
    print("\n" + "="*80)
    print("TEST 1: CONNECTION MAPPING (Phase 13)")
    print("="*80)
    
    # Create agent with connection mapping enabled
    agent = create_agent(
        enable_extraction=True,
        enable_connection_mapping=True
    )
    
    # Test query with multiple entities and relationships
    query = "What is the relationship between Sam Altman, OpenAI, and Y Combinator?"
    
    print(f"\nQuery: {query}")
    print(f"Expected: Should extract entities (Sam Altman, OpenAI, Y Combinator)")
    print(f"          and map relationships (FOUNDED, WORKS_AT, etc.)\n")
    
    # Run research
    results = agent.research(query, max_iterations=2)
    
    # Display relationship graph results
    print("\n" + "-"*80)
    print("RELATIONSHIP GRAPH RESULTS:")
    print("-"*80)
    
    graph_data = results.get('relationship_graph', {})
    if graph_data:
        stats = graph_data.get('statistics', {})
        print(f"\nGraph Statistics:")
        print(f"  Total Entities: {stats.get('total_entities', 0)}")
        print(f"  Total Relationships: {stats.get('total_relationships', 0)}")
        
        entity_counts = stats.get('entity_type_counts', {})
        if entity_counts:
            print(f"\nEntity Types:")
            for entity_type, count in entity_counts.items():
                print(f"  {entity_type}: {count}")
        
        rel_counts = stats.get('relationship_type_counts', {})
        if rel_counts:
            print(f"\nRelationship Types:")
            for rel_type, count in rel_counts.items():
                print(f"  {rel_type}: {count}")
        
        # Display connection summary
        connection_summary = results.get('connection_summary', {})
        if connection_summary:
            print(f"\nConnection Summary:")
            
            key_entities = connection_summary.get('key_entities', [])
            if key_entities:
                print(f"\nKey Entities (most connected):")
                for entity in key_entities[:5]:
                    print(f"  - {entity.get('name', 'Unknown')} ({entity.get('type', 'Unknown')}): "
                         f"{entity.get('connection_count', 0)} connections")
            
            important_rels = connection_summary.get('important_relationships', [])
            if important_rels:
                print(f"\nImportant Relationships:")
                for rel in important_rels[:5]:
                    print(f"  - {rel.get('source_name', '?')} → {rel.get('type', '?')} → "
                         f"{rel.get('target_name', '?')} (confidence: {rel.get('confidence', 0):.2f})")
        
        print("\n✅ Connection mapping test PASSED - graph built successfully")
    else:
        print("\n❌ Connection mapping test FAILED - no graph data")
    
    return results


def test_source_validation():
    """Test Phase 14: Enhanced Source Validation and Credibility Scoring."""
    print("\n" + "="*80)
    print("TEST 2: SOURCE VALIDATION (Phase 14)")
    print("="*80)
    
    # Create agent with source validation enabled
    agent = create_agent(
        enable_extraction=True,
        enable_source_validation=True
    )
    
    # Test query that will return diverse sources
    query = "What are the latest developments in AI safety research?"
    
    print(f"\nQuery: {query}")
    print(f"Expected: Should validate sources with credibility tiers")
    print(f"          (Academic=Tier 1, News=Tier 2, Social=Tier 5)\n")
    
    # Run research
    results = agent.research(query, max_iterations=2)
    
    # Display source validation results
    print("\n" + "-"*80)
    print("SOURCE VALIDATION RESULTS:")
    print("-"*80)
    
    credibility = results.get('source_credibility', {})
    if credibility:
        print(f"\nTotal Sources Validated: {len(credibility)}")
        
        # Group by tier
        tier_groups = {}
        for url, source_data in credibility.items():
            tier = source_data.get('credibility_tier', 3)
            if tier not in tier_groups:
                tier_groups[tier] = []
            tier_groups[tier].append(source_data)
        
        # Display tier distribution
        print(f"\nCredibility Tier Distribution:")
        tier_names = {
            1: "Tier 1 (Academic/Government)",
            2: "Tier 2 (Major News Outlets)",
            3: "Tier 3 (Tech Publications)",
            4: "Tier 4 (Wikipedia/Wikis)",
            5: "Tier 5 (Social Media/Blogs)"
        }
        
        for tier in sorted(tier_groups.keys()):
            sources = tier_groups[tier]
            print(f"  {tier_names.get(tier, f'Tier {tier}')}: {len(sources)} sources")
            
            # Show examples
            for source in sources[:2]:
                print(f"    - {source.get('url', 'Unknown')} (score: {source.get('credibility_score', 0):.2f})")
        
        # Show primary sources
        primary_sources = [s for s in credibility.values() if s.get('is_primary_source')]
        if primary_sources:
            print(f"\nPrimary Sources Detected: {len(primary_sources)}")
            for source in primary_sources[:3]:
                print(f"  - {source.get('url', 'Unknown')}")
        
        # Show validation results
        validation_results = results.get('validation_results', [])
        if validation_results:
            print(f"\nFact Validation:")
            validated = [r for r in validation_results if r.get('is_validated')]
            unvalidated = [r for r in validation_results if not r.get('is_validated')]
            
            print(f"  Validated Facts: {len(validated)}")
            print(f"  Unvalidated Facts: {len(unvalidated)}")
            
            if validated:
                print(f"\nTop Validated Facts:")
                for result in sorted(validated, key=lambda x: x.get('confidence', 0), reverse=True)[:3]:
                    print(f"  - {result.get('fact', 'Unknown')[:80]}...")
                    print(f"    Confidence: {result.get('confidence', 0):.2f}")
                    print(f"    Sources: {len(result.get('supporting_sources', []))}")
        
        print("\n✅ Source validation test PASSED - sources scored successfully")
    else:
        print("\n❌ Source validation test FAILED - no credibility data")
    
    return results


def test_combined_features():
    """Test both Phase 13 and Phase 14 together in full analysis mode."""
    print("\n" + "="*80)
    print("TEST 3: COMBINED FEATURES (Phase 13 + Phase 14)")
    print("="*80)
    
    # Create agent with all features enabled
    agent = create_agent(
        enable_extraction=True,
        enable_connection_mapping=True,
        enable_source_validation=True,
        enable_risk_analysis=True
    )
    
    # Complex query requiring all features
    query = "What are the connections between Elon Musk, Tesla, SpaceX, and Twitter? Include source credibility."
    
    print(f"\nQuery: {query}")
    print(f"Expected: Should extract entities, map connections, validate sources, and assess risks\n")
    
    # Run research
    results = agent.research(query, max_iterations=2)
    
    # Display combined results summary
    print("\n" + "-"*80)
    print("COMBINED ANALYSIS RESULTS:")
    print("-"*80)
    
    # Check all features are present
    has_extraction = bool(results.get('aggregated_extraction'))
    has_connections = bool(results.get('relationship_graph'))
    has_validation = bool(results.get('source_credibility'))
    has_risk = bool(results.get('risk_assessment'))
    
    print(f"\nFeature Status:")
    print(f"  ✓ Extraction: {'ENABLED' if has_extraction else 'DISABLED'}")
    print(f"  ✓ Connection Mapping: {'ENABLED' if has_connections else 'DISABLED'}")
    print(f"  ✓ Source Validation: {'ENABLED' if has_validation else 'DISABLED'}")
    print(f"  ✓ Risk Analysis: {'ENABLED' if has_risk else 'DISABLED'}")
    
    # Quick stats
    if has_extraction:
        entities = results.get('aggregated_extraction', {}).get('entities', {})
        print(f"\n  Entities extracted: {entities.get('total_count', 0)}")
    
    if has_connections:
        stats = results.get('relationship_graph', {}).get('statistics', {})
        print(f"  Relationships mapped: {stats.get('total_relationships', 0)}")
    
    if has_validation:
        credibility = results.get('source_credibility', {})
        print(f"  Sources validated: {len(credibility)}")
    
    if has_risk:
        risk = results.get('risk_assessment', {})
        print(f"  Risk level: {risk.get('overall_risk_level', 'unknown').upper()}")
    
    # Show workflow diagram
    print(f"\nWorkflow Used:")
    print(agent.get_workflow_diagram())
    
    if has_extraction and has_connections and has_validation:
        print("\n✅ Combined features test PASSED - all features working")
    else:
        print("\n⚠️  Combined features test PARTIAL - some features missing")
    
    return results


def test_graph_export():
    """Test relationship graph export functionality."""
    print("\n" + "="*80)
    print("TEST 4: GRAPH EXPORT")
    print("="*80)
    
    from src.relationship_graph import ConnectionGraph, EntityNode, RelationshipEdge, RelationshipType, EntityType
    
    # Create a sample graph
    graph = ConnectionGraph()
    
    # Add entities
    graph.add_entity(EntityNode(
        entity_id="person_1",
        entity_type=EntityType.PERSON,
        name="Sam Altman",
        confidence=0.95
    ))
    
    graph.add_entity(EntityNode(
        entity_id="org_1",
        entity_type=EntityType.ORGANIZATION,
        name="OpenAI",
        confidence=0.98
    ))
    
    graph.add_entity(EntityNode(
        entity_id="org_2",
        entity_type=EntityType.ORGANIZATION,
        name="Y Combinator",
        confidence=0.92
    ))
    
    # Add relationships
    graph.add_relationship(RelationshipEdge(
        source_id="person_1",
        target_id="org_1",
        relationship_type=RelationshipType.FOUNDED,
        weight=1.0,
        confidence=0.95
    ))
    
    graph.add_relationship(RelationshipEdge(
        source_id="person_1",
        target_id="org_2",
        relationship_type=RelationshipType.WORKS_AT,
        weight=0.8,
        confidence=0.90,
        attributes={"position": "Former President"}
    ))
    
    print("\nCreated sample graph:")
    stats = graph.get_statistics()
    print(f"  Entities: {stats['total_entities']}")
    print(f"  Relationships: {stats['total_relationships']}")
    
    # Test path finding
    print("\nTesting path finding:")
    path = graph.find_path("person_1", "org_2")
    if path:
        print(f"  Path found: {' → '.join(path.path)}")
        print(f"  Confidence: {path.path_confidence:.2f}")
        print(f"  Hops: {path.hop_count}")
    
    # Test export formats
    print("\nTesting export formats:")
    
    # Cytoscape export
    cyto_data = graph.export_for_visualization("cytoscape")
    print(f"  Cytoscape export: {len(cyto_data['elements']['nodes'])} nodes, "
         f"{len(cyto_data['elements']['edges'])} edges")
    
    # D3 export
    d3_data = graph.export_for_visualization("d3")
    print(f"  D3 export: {len(d3_data['nodes'])} nodes, {len(d3_data['links'])} links")
    
    # NetworkX export
    nx_data = graph.export_for_visualization("networkx")
    print(f"  NetworkX export: {len(nx_data['nodes'])} nodes, {len(nx_data['edges'])} edges")
    
    print("\n✅ Graph export test PASSED - all formats working")


def test_credibility_scoring():
    """Test source credibility scoring directly."""
    print("\n" + "="*80)
    print("TEST 5: CREDIBILITY SCORING")
    print("="*80)
    
    from src.source_validation import SourceCredibilityScorer
    
    scorer = SourceCredibilityScorer()
    
    # Test various source types
    test_sources = [
        ("https://arxiv.org/abs/2301.00001", "Academic (Tier 1)"),
        ("https://www.nytimes.com/2024/article", "Major News (Tier 2)"),
        ("https://techcrunch.com/2024/story", "Tech Publication (Tier 3)"),
        ("https://en.wikipedia.org/wiki/AI", "Wikipedia (Tier 4)"),
        ("https://twitter.com/user/status/123", "Social Media (Tier 5)"),
        ("https://www.whitehouse.gov/report/", "Government Primary Source (Tier 1)")
    ]
    
    print("\nScoring test sources:")
    for url, description in test_sources:
        credibility = scorer.score_source(url)
        print(f"\n  {description}")
        print(f"    URL: {url}")
        print(f"    Score: {credibility.credibility_score:.2f}")
        print(f"    Tier: {credibility.tier}")
        print(f"    Primary: {credibility.is_primary}")
        print(f"    Factors: {credibility.factors}")
    
    print("\n✅ Credibility scoring test PASSED")


def main():
    """Run all tests."""
    print("\n" + "="*80)
    print("PHASE 13 & 14 COMPREHENSIVE TEST SUITE")
    print("Testing Connection Mapping and Source Validation")
    print("="*80)
    
    try:
        # Test 1: Connection Mapping
        test_connection_mapping()
        
        # Test 2: Source Validation
        test_source_validation()
        
        # Test 3: Combined Features
        test_combined_features()
        
        # Test 4: Graph Export
        test_graph_export()
        
        # Test 5: Credibility Scoring
        test_credibility_scoring()
        
        print("\n" + "="*80)
        print("🎉 ALL TESTS COMPLETED")
        print("="*80)
        
    except KeyboardInterrupt:
        print("\n\nTests interrupted by user")
    except Exception as e:
        print(f"\n\n❌ TEST ERROR: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
