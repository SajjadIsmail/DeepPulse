"""
Quick test of Phase 11 fact extraction capabilities.
Demonstrates entity recognition, biographical extraction, and fact verification.
"""

from src.extraction import create_fact_extractor

# Sample text with biographical and financial information
sample_text = """
Elon Musk was born on June 28, 1971, in Pretoria, South Africa. He is a business 
magnate, investor, and engineer. Musk attended the University of Pretoria before 
moving to Canada at age 18. He later transferred to the University of Pennsylvania, 
where he received bachelor's degrees in Economics and Physics.

He is the founder, CEO, and chief engineer of SpaceX; CEO and product architect of 
Tesla, Inc.; owner and CTO of X Corp (formerly Twitter); founder of The Boring Company; 
co-founder of Neuralink and OpenAI.

In 2022, Musk completed a $44 billion acquisition of Twitter. He serves on the board 
of several companies and has invested in numerous startups. His net worth has been 
estimated at over $200 billion, making him one of the wealthiest people in the world.
"""

def test_extraction():
    """Test the fact extraction system."""
    print("=" * 80)
    print("PHASE 11: Deep Fact Extraction Test")
    print("=" * 80)
    
    # Create extractor
    extractor = create_fact_extractor()
    
    if not extractor.is_available:
        print("\n⚠️  spaCy not available. Fact extraction cannot be demonstrated.")
        print("Install with: pip install spacy && python -m spacy download en_core_web_sm")
        return
    
    print("\n✅ Extractor initialized successfully\n")
    
    # Extract entities and facts
    results = extractor.extract_from_text(sample_text, "test://sample")
    
    # Display results
    print("📊 EXTRACTION RESULTS")
    print("=" * 80)
    
    # Entities
    entities = results.get('entities', {})
    print(f"\n🔍 Total Entities Found: {entities.get('total_count', 0)}")
    
    print(f"\n👤 People ({len(entities.get('people', []))} found):")
    for person in entities.get('people', [])[:5]:
        print(f"   • {person['text']}")
    
    print(f"\n🏢 Organizations ({len(entities.get('organizations', []))} found):")
    for org in entities.get('organizations', [])[:5]:
        print(f"   • {org['text']}")
    
    print(f"\n📍 Locations ({len(entities.get('locations', []))} found):")
    for loc in entities.get('locations', [])[:5]:
        print(f"   • {loc['text']}")
    
    print(f"\n📅 Dates ({len(entities.get('dates', []))} found):")
    for date in entities.get('dates', [])[:5]:
        print(f"   • {date['text']}")
    
    # Biographical data
    bio = results.get('biographical', {})
    if bio.get('name'):
        print(f"\n📋 BIOGRAPHICAL DATA")
        print("=" * 80)
        print(f"Name: {bio.get('name')}")
        print(f"Birth Date: {bio.get('birth_date', 'Not found')}")
        print(f"Birth Place: {bio.get('birth_place', 'Not found')}")
        print(f"\nEducation:")
        for edu in bio.get('education', []):
            print(f"   • {edu.get('institution')}")
        print(f"\nOccupations:")
        for occ in bio.get('occupations', [])[:5]:
            print(f"   • {occ}")
    
    # Financial connections
    financial = results.get('financial_connections', [])
    if financial:
        print(f"\n💰 FINANCIAL CONNECTIONS ({len(financial)} found)")
        print("=" * 80)
        for conn in financial[:5]:
            print(f"Entity: {conn['entity_name']}")
            print(f"Type: {conn['connection_type']}")
            if conn.get('amount'):
                print(f"Amount: {conn['amount']}")
            print(f"Confidence: {conn['confidence']:.2f}")
            print()
    
    print("\n" + "=" * 80)
    print("✅ Extraction test complete!")
    print("=" * 80)

if __name__ == "__main__":
    test_extraction()
