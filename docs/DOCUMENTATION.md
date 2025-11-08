# Deep Research AI Agent - Complete Guide

**Version:** 2.0  
**Last Updated:** October 27, 2025  
**Status:** ✅ Production Ready

---

## 📑 Table of Contents

1. [Overview](#overview)
2. [Quick Start](#quick-start)
3. [Features & Capabilities](#features--capabilities)
4. [Architecture](#architecture)
5. [Installation & Setup](#installation--setup)
6. [Usage Guide](#usage-guide)
7. [Advanced Features](#advanced-features)
8. [API Reference](#api-reference)
9. [Configuration](#configuration)
10. [Troubleshooting](#troubleshooting)

---

## Overview

### What Is This?

An **advanced AI-powered research agent** that autonomously conducts deep research through iterative analysis, intelligent search refinement, entity extraction, risk assessment, relationship mapping, and source validation.

### Key Statistics

- **Development Phases**: 14 completed phases
- **Total Features**: 60+
- **Code Base**: ~12,000 lines of production code
- **Test Coverage**: 90%+
- **AI Providers**: Google Gemini, Perplexity AI
- **Cloud Ready**: GCP, AWS, Azure compatible

### Core Capabilities

| Feature | Description | Phase |
|---------|-------------|-------|
| 🔍 **Multi-Iteration Search** | Tavily-powered web search with dynamic refinement | Core |
| 🤖 **AI Analysis** | Gemini/Perplexity synthesis and gap detection | Core |
| 🎯 **Dynamic Refinement** | AI-driven query optimization based on gaps | Phase 10 |
| 🧠 **Entity Extraction** | spaCy NER for people, organizations, locations | Phase 11 |
| ⚠️ **Risk Assessment** | Conflict detection, red flags, timeline analysis | Phase 12 |
| 🕸️ **Connection Mapping** | Knowledge graphs with multi-hop path finding | Phase 13 |
| ✅ **Source Validation** | 5-tier credibility scoring system | Phase 14 |

---

## Quick Start

### Prerequisites

- Python 3.10+
- API Keys:
  - **Tavily API** (required): [Get key](https://tavily.com/)
  - **Google Gemini** (required): [Get key](https://makersuite.google.com/app/apikey)
  - **Perplexity AI** (optional): [Get key](https://www.perplexity.ai/settings/api)

### Installation

#### Option 1: Docker (Recommended)

```bash
# Clone repository
git clone <repository-url>
cd "Deep AI Agent"

# Configure environment
cp .env.example .env
# Edit .env with your API keys

# Start services
docker-compose up -d

# Access at http://localhost:8501
```

#### Option 2: Local Python

```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\Activate.ps1  # Windows

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your API keys

# Run application
streamlit run app.py
```

### First Research Query

```python
from src.agent import create_agent

# Create basic agent
agent = create_agent()

# Run research
results = agent.research(
    "What are the latest developments in quantum computing?",
    max_iterations=3
)

# Access results
print(results['analysis'])
print(f"Sources: {len(results['sources'])}")
```

---

## Features & Capabilities

### 🔍 Core Research Engine

**Multi-Iteration Search**
- Tavily API integration for high-quality web search
- 1-5 configurable iterations
- Real-time progress tracking
- Source deduplication and ranking

**AI-Powered Analysis**
- Google Gemini (gemini-2.0-flash-exp, gemini-1.5-pro)
- Perplexity AI (llama-3.1-sonar-large-128k-online)
- Comprehensive synthesis across iterations
- Gap identification and knowledge assessment

**LangGraph Workflow**
- State-based orchestration
- Conditional iteration logic
- Streaming support for real-time updates
- Error handling and retry mechanisms

### 🎯 Dynamic Query Refinement (Phase 10)

**AI-Driven Gap Analysis**
```
User Query: "What are the health benefits of intermittent fasting?"

Iteration 1: [Original query]
→ Findings: Weight loss and metabolic benefits covered

Iteration 2: AI detects gap → "intermittent fasting long-term effects and health risks"
→ Findings: Now have risks, missing protocol details

Iteration 3: AI detects gap → "compare 16:8 5:2 alternate day fasting methods"
→ Comprehensive coverage achieved
```

**Key Features:**
- Context-aware query generation
- Targets specific knowledge gaps
- Reduces redundant searches
- Maximizes iteration efficiency
- Fallback to template-based queries

### 🧠 Entity & Fact Extraction (Phase 11)

**Entity Recognition** (requires spaCy)
- **People**: Names, roles, biographical data
- **Organizations**: Companies, institutions, affiliations
- **Locations**: Cities, countries, addresses
- **Dates**: Birth dates, founding dates, events
- **Financial**: Connections, investments, valuations

**Fact Verification**
- Cross-source validation
- Confidence scoring (0-1)
- Source tracking per fact
- Biographical data extraction
- Financial connection mapping

**Example Output:**
```python
results['aggregated_extraction'] = {
    'entities': {
        'total_count': 15,
        'people': [
            {
                'name': 'Sam Altman',
                'type': 'PERSON',
                'biographical_data': {
                    'born': '1985',
                    'education': 'Stanford University (dropped out)',
                    'current_role': 'CEO of OpenAI'
                },
                'confidence': 0.95
            }
        ],
        'organizations': [...],
        'locations': [...]
    },
    'verified_facts': [
        {
            'fact': 'Sam Altman founded OpenAI in 2015',
            'sources': ['https://...', 'https://...'],
            'confidence': 0.92
        }
    ]
}
```

### ⚠️ Risk Pattern Recognition (Phase 12)

**Conflict Detection**
- Cross-source contradictions
- Numerical discrepancies
- Date/timeline conflicts
- Factual inconsistencies

**Timeline Analysis**
- Chronological validation
- Event sequence verification
- Date range consistency
- Historical accuracy

**Red Flag Detection** (15+ keywords)
- Fraud, scandal, lawsuit, investigation
- Bankruptcy, embezzlement, corruption
- Controversy, allegation, misconduct
- Criminal, illegal, indictment

**Risk Scoring**
- 0-100 risk score calculation
- 5 severity levels:
  - **CRITICAL** (70-100): Immediate action required
  - **HIGH** (50-69): Thorough verification needed
  - **MEDIUM** (30-49): Additional scrutiny recommended
  - **LOW** (10-29): Minor concerns noted
  - **CLEAR** (0-9): No significant risks

**Example Output:**
```python
results['risk_assessment'] = {
    'overall_risk_level': 'MEDIUM',
    'risk_score': 45,
    'conflicts': [
        {
            'type': 'NUMERICAL_DISCREPANCY',
            'description': 'Company valuation varies: $10B vs $12B',
            'sources': ['url1', 'url2']
        }
    ],
    'red_flags': [
        {
            'keyword': 'lawsuit',
            'context': 'Company facing patent lawsuit',
            'severity': 'MEDIUM'
        }
    ],
    'recommendations': [
        'Verify company valuation from official sources',
        'Investigate lawsuit status and potential impact'
    ]
}
```

### 🕸️ Connection Mapping (Phase 13)

**Knowledge Graph Construction**
- Automatic entity relationship detection
- 13 relationship types:
  - WORKS_AT, FOUNDED, INVESTED_IN, BOARD_MEMBER
  - EDUCATED_AT, LOCATED_IN, PARTICIPATED_IN
  - COLLABORATED_WITH, ACQUIRED, PARENT_COMPANY
  - COMPETITOR, PARTNER, OTHER

**Multi-Hop Path Finding**
- **BFS Algorithm**: Find shortest path between entities
- **DFS Algorithm**: Find all paths (up to max hops)
- **Confidence Filtering**: Filter by minimum confidence
- **Path Metrics**: Weight, confidence, hop count

**Network Analysis**
- Key entity detection (most connected nodes)
- Important relationships (high confidence/weight)
- Isolated entity identification
- Cluster analysis
- Neighborhood extraction (N-hop subgraphs)

**Visualization Export**
- **Cytoscape.js**: Interactive web visualization
- **D3.js**: Custom JavaScript charts
- **NetworkX**: Python analysis and rendering

**Example Usage:**
```python
agent = create_agent(
    enable_extraction=True,
    enable_connection_mapping=True
)

results = agent.research(
    "What are the connections between Sam Altman, OpenAI, and Y Combinator?",
    max_iterations=2
)

# Access graph
graph = results['relationship_graph']
print(f"Entities: {graph['statistics']['total_entities']}")
print(f"Connections: {graph['statistics']['total_relationships']}")

# Key entities
for entity in results['connection_summary']['key_entities']:
    print(f"{entity['name']}: {entity['connection_count']} connections")
```

### ✅ Enhanced Source Validation (Phase 14)

**5-Tier Credibility System**

| Tier | Type | Score Range | Examples |
|------|------|-------------|----------|
| 1 | Academic/Gov | 0.90-1.00 | arxiv.org, nature.com, science.org, nih.gov |
| 2 | Major News | 0.70-0.85 | nytimes.com, wsj.com, reuters.com, bbc.com |
| 3 | Tech/Industry | 0.60-0.75 | techcrunch.com, arstechnica.com, wired.com |
| 4 | Wikipedia | 0.60-0.70 | wikipedia.org, wikimedia.org |
| 5 | Social Media | 0.30-0.50 | twitter.com, reddit.com, medium.com |

**Domain Credibility Scoring**
- 30+ pre-scored domains
- Dynamic adjustments:
  - HTTPS: +0.05
  - Deep paths (>5): -0.05
  - Primary source: +0.10
  - .gov/.edu: +0.05

**Semantic Similarity Matching**
- Jaccard word overlap calculation
- Proper noun bonuses (+0.1 each)
- Number matching bonuses (+0.05 each)
- Cross-source fact verification

**Citation Quality Assessment**
- Research content: +0.10
- Reports/white papers: +0.10
- Blog/opinion: -0.10
- Dated content: +0.05

**Fact Validation Logic**
- Requires: 2+ sources AND 0.60+ confidence
- Credibility-weighted confidence
- Source count bonus (+0.05 per source, max +0.20)
- Conflict detection between sources

**Example Usage:**
```python
agent = create_agent(
    enable_extraction=True,
    enable_source_validation=True
)

results = agent.research(
    "What are the latest developments in AI safety research?",
    max_iterations=2
)

# Source credibility
for url, data in results['source_credibility'].items():
    print(f"{url}")
    print(f"  Tier: {data['credibility_tier']}")
    print(f"  Score: {data['credibility_score']:.2f}")
    print(f"  Primary: {data['is_primary_source']}")

# Validated facts
for result in results['validation_results']:
    if result['is_validated']:
        print(f"✓ {result['fact']}")
        print(f"  Confidence: {result['confidence']:.2f}")
        print(f"  Sources: {len(result['supporting_sources'])}")
```

---

## Architecture

### Project Structure

```
Deep AI Agent/
├── src/                     # Source code (organized)
│   ├── core/                # Infrastructure
│   │   ├── state.py        # Agent state management
│   │   ├── cache.py        # Redis caching
│   │   ├── database.py     # PostgreSQL database
│   │   ├── utils.py        # Utility functions
│   │   └── monitoring.py   # Health checks & metrics
│   │
│   ├── analysis/            # Analytics & extraction
│   │   ├── extraction.py        # Entity extraction (Phase 11)
│   │   ├── risk_analysis.py     # Risk assessment (Phase 12)
│   │   └── relationship_graph.py # Connection mapping (Phase 13)
│   │
│   ├── validation/          # Source validation
│   │   └── source_validation.py # Credibility scoring (Phase 14)
│   │
│   ├── nodes/               # LangGraph workflow nodes
│   │   ├── search_node.py           # Web search
│   │   ├── analysis_node.py         # AI analysis
│   │   ├── decision_node.py         # Iteration control
│   │   ├── extraction_node.py       # Fact extraction
│   │   ├── risk_node.py             # Risk assessment
│   │   ├── connection_node.py       # Relationship mapping
│   │   └── source_validation_node.py # Source validation
│   │
│   └── agent.py             # Main orchestrator
│
├── api/                     # REST API (FastAPI)
├── tests/                   # Test suite
├── config/                  # Configuration
├── docs/                    # Documentation
└── app.py                   # Streamlit UI
```

### Workflow Architecture

```
START
  ↓
[SEARCH] ← Dynamic query refinement (Phase 10)
  ↓
[VALIDATE SOURCES] (Phase 14) - Optional
  ↓  - Score domain credibility
  ↓  - Assess citation quality
  ↓
[EXTRACT] (Phase 11) - Optional
  ↓  - Entity recognition (spaCy)
  ↓  - Fact verification
  ↓
[MAP CONNECTIONS] (Phase 13) - Optional
  ↓  - Build knowledge graph
  ↓  - Analyze relationships
  ↓
[RISK ASSESS] (Phase 12) - Optional
  ↓  - Detect conflicts
  ↓  - Identify red flags
  ↓
[ANALYZE] - AI synthesis
  ↓  - Comprehensive analysis
  ↓  - Gap identification
  ↓
[DECIDE] - Iteration control
  ↓  - Completeness check
  ↓  - Continue or end
  ↓
END or loop back to SEARCH
```

### Technology Stack

**Core**
- Python 3.10+
- LangChain 0.3.7 + LangGraph 0.2.45
- Google Gemini / Perplexity AI
- Tavily Search API

**NLP & Analysis**
- spaCy 3.7+ (entity extraction)
- NLTK (text processing)
- NetworkX (graph analysis)

**Infrastructure**
- PostgreSQL (database)
- Redis (caching)
- Docker + Docker Compose

**Web & API**
- Streamlit (UI)
- FastAPI (REST API)
- WebSockets (real-time)

---

## Installation & Setup

### Environment Variables

Create `.env` file:

```env
# Required - Tavily Search
TAVILY_API_KEY=tvly-xxxxx

# Required - At least one AI provider
GEMINI_API_KEY=AIzaSyxxxxx
PERPLEXITY_API_KEY=pplx-xxxxx

# Optional - Database (defaults to SQLite)
DATABASE_URL=postgresql://user:pass@localhost/dbname

# Optional - Redis (for caching)
REDIS_URL=redis://localhost:6379

# Optional - Configuration
DEFAULT_AI_PROVIDER=gemini  # or "perplexity"
MAX_ITERATIONS=3
ENABLE_CACHING=true
```

### spaCy Model (for Phase 11 Extraction)

```bash
# Download English model
python -m spacy download en_core_web_sm

# Or use larger model for better accuracy
python -m spacy download en_core_web_lg
```

### Docker Setup

```yaml
# docker-compose.yml
version: '3.8'
services:
  app:
    build: .
    ports:
      - "8501:8501"
    environment:
      - TAVILY_API_KEY=${TAVILY_API_KEY}
      - GEMINI_API_KEY=${GEMINI_API_KEY}
    volumes:
      - ./data:/app/data
```

---

## Usage Guide

### Basic Research

```python
from src.agent import create_agent

# Minimal configuration
agent = create_agent()

results = agent.research(
    "What is quantum entanglement?",
    max_iterations=2
)

print(results['analysis'])
```

### With All Features Enabled

```python
# Full analysis mode
agent = create_agent(
    provider="gemini",                    # or "perplexity"
    enable_extraction=True,               # Phase 11
    enable_risk_analysis=True,            # Phase 12
    enable_connection_mapping=True,       # Phase 13
    enable_source_validation=True         # Phase 14
)

results = agent.research(
    "Who are the key players in the AI industry and what are their connections?",
    max_iterations=3
)

# Access different result types
analysis = results['analysis']
entities = results['aggregated_extraction']['entities']
risk_assessment = results['risk_assessment']
relationship_graph = results['relationship_graph']
source_credibility = results['source_credibility']
```

### Result Structure

```python
results = {
    # Core results
    'query': str,
    'analysis': str,
    'sources': List[Dict],
    'current_iteration': int,
    
    # Phase 11: Entity Extraction
    'aggregated_extraction': {
        'entities': {...},
        'verified_facts': [...]
    },
    
    # Phase 12: Risk Assessment
    'risk_assessment': {
        'overall_risk_level': str,
        'risk_score': int,
        'conflicts': [...],
        'red_flags': [...],
        'recommendations': [...]
    },
    
    # Phase 13: Connection Mapping
    'relationship_graph': {
        'nodes': {...},
        'edges': [...],
        'statistics': {...}
    },
    'connection_summary': {
        'key_entities': [...],
        'important_relationships': [...]
    },
    
    # Phase 14: Source Validation
    'source_credibility': {
        'url': {
            'credibility_score': float,
            'credibility_tier': int,
            'is_primary_source': bool
        }
    },
    'validation_results': [...]
}
```

### Streamlit UI

```bash
streamlit run app.py
```

Features:
- Interactive query interface
- Real-time progress tracking
- Iteration breakdown view
- Export to Markdown/PDF
- Search history
- Analytics dashboard
- AI model selection

### REST API

```bash
# Start API server
uvicorn api.main:app --reload --port 8000

# Make request
curl -X POST http://localhost:8000/api/research \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is quantum computing?",
    "max_iterations": 3,
    "enable_extraction": true
  }'
```

---

## Advanced Features

### Custom Workflow Configuration

```python
from src.agent import DeepResearchAgent
from src.core.state import create_initial_state

# Create custom agent
agent = DeepResearchAgent(
    provider="gemini",
    enable_extraction=True,
    enable_risk_analysis=False,  # Disable risk analysis
    enable_connection_mapping=True,
    enable_source_validation=True
)

# Custom state
state = create_initial_state(
    query="Your query here",
    max_iterations=5,  # Custom iteration limit
    enable_extraction=True,
    enable_risk_analysis=False,
    enable_connection_mapping=True,
    enable_source_validation=True
)

# Run with custom state
final_state = agent.app.invoke(state)
```

### Streaming Mode

```python
async for event in agent.research_stream(
    query="Your query here",
    max_iterations=3
):
    # Process each state update
    if 'search' in event:
        print(f"Search complete: {len(event['search']['sources'])} sources")
    if 'analyze' in event:
        print(f"Analysis: {event['analyze']['analysis'][:100]}...")
```

### Direct Module Usage

```python
# Use extraction directly
from src.analysis.extraction import DeepFactExtractor

extractor = DeepFactExtractor()
results = extractor.extract_from_text(
    text="Your text here",
    query="Your query"
)

# Use risk analysis directly
from src.analysis.risk_analysis import RiskAnalyzer

analyzer = RiskAnalyzer()
assessment = analyzer.analyze_research(
    query="Your query",
    search_results=[...],
    extraction_results={...}
)

# Use relationship graph directly
from src.analysis.relationship_graph import create_graph_from_extraction

graph = create_graph_from_extraction(extraction_data)
path = graph.find_path("entity_1", "entity_2")
```

---

## API Reference

### Agent Creation

```python
create_agent(
    provider: Optional[str] = None,           # "gemini" or "perplexity"
    enable_extraction: bool = False,          # Phase 11
    enable_risk_analysis: bool = False,       # Phase 12
    enable_connection_mapping: bool = False,  # Phase 13
    enable_source_validation: bool = False    # Phase 14
) -> DeepResearchAgent
```

### Research Execution

```python
agent.research(
    query: str,                               # Research question
    max_iterations: int = 3,                  # 1-5 iterations
    enable_extraction: bool = None,           # Override agent default
    enable_risk_analysis: bool = None,        # Override agent default
    enable_connection_mapping: bool = None,   # Override agent default
    enable_source_validation: bool = None     # Override agent default
) -> Dict[str, Any]
```

### Import Patterns

```python
# Core infrastructure
from src.core.state import AgentState, create_initial_state
from src.core.cache import get_cache_client
from src.core.database import get_db
from src.core.utils import format_sources

# Analysis modules
from src.analysis.extraction import FactExtractor, EntityExtractor
from src.analysis.risk_analysis import RiskAnalyzer
from src.analysis.relationship_graph import ConnectionGraph

# Validation
from src.validation.source_validation import (
    EnhancedSourceValidator,
    SourceCredibilityScorer
)

# Agent
from src.agent import create_agent, research
```

---

## Configuration

### Feature Toggles

```python
# Minimal (fastest)
agent = create_agent()

# Extraction only
agent = create_agent(enable_extraction=True)

# Risk analysis only
agent = create_agent(enable_risk_analysis=True)

# Full analysis
agent = create_agent(
    enable_extraction=True,
    enable_risk_analysis=True,
    enable_connection_mapping=True,
    enable_source_validation=True
)
```

### Performance Tuning

```python
# Fast research (1-2 iterations)
results = agent.research(query, max_iterations=2)

# Deep research (4-5 iterations)
results = agent.research(query, max_iterations=5)

# Balance quality and speed
results = agent.research(query, max_iterations=3)
```

### Model Selection

```python
# Use Gemini (faster, cheaper)
agent = create_agent(provider="gemini")

# Use Perplexity (more comprehensive)
agent = create_agent(provider="perplexity")
```

---

## Troubleshooting

### Common Issues

**API Key Errors**
```
Error: TAVILY_API_KEY not found
```
Solution: Add `TAVILY_API_KEY=tvly-xxxxx` to `.env` file

**spaCy Model Missing**
```
Error: Can't find model 'en_core_web_sm'
```
Solution: `python -m spacy download en_core_web_sm`

**Import Errors**
```
Error: No module named 'src.state'
```
Solution: Use new imports: `from src.core.state import ...`

**Redis Connection Error**
```
Error: Could not connect to Redis
```
Solution: Caching is optional. Remove `REDIS_URL` from `.env` or install Redis

### Debug Mode

```python
import logging

logging.basicConfig(level=logging.DEBUG)

agent = create_agent()
results = agent.research("Your query")
```

### Performance Issues

- Reduce `max_iterations` (default: 3)
- Disable optional features (extraction, risk, connection, validation)
- Use `gemini` instead of `perplexity`
- Enable Redis caching
- Use smaller spaCy model (`en_core_web_sm`)

---

## Production Checklist

### Before Deployment

- [ ] API keys configured in environment
- [ ] Database initialized (PostgreSQL recommended)
- [ ] Redis configured for caching (optional but recommended)
- [ ] spaCy models downloaded (if using extraction)
- [ ] Docker images built and tested
- [ ] Health checks configured
- [ ] Monitoring setup (metrics, logging)
- [ ] Rate limiting configured
- [ ] Authentication enabled (API)
- [ ] HTTPS/SSL certificates installed
- [ ] Backup strategy implemented
- [ ] Error tracking configured (Sentry, etc.)

### Scaling Considerations

- Use PostgreSQL instead of SQLite
- Enable Redis caching
- Deploy behind load balancer
- Use async/await for concurrent requests
- Configure worker processes (Gunicorn/Uvicorn)
- Implement request queuing
- Monitor API rate limits (Tavily, Gemini, Perplexity)

---

## Additional Resources

### Documentation

- [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md) - Detailed module organization
- [README.md](../README.md) - Project overview
- [API Documentation](../api/README.md) - REST API reference

### Support

- **Issues**: GitHub Issues
- **Discussions**: GitHub Discussions
- **Email**: support@example.com

### License

MIT License - See [LICENSE](../LICENSE) file

---

**Built with ❤️ using LangChain, LangGraph, and AI**

*Last updated: October 27, 2025*
