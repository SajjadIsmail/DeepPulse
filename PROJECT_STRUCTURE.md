# Deep Research Agent - Project Structure

## 📁 Directory Organization

```
Deep AI Agent/
├── src/                          # Source code
│   ├── core/                     # Core infrastructure
│   │   ├── __init__.py
│   │   ├── state.py             # Agent state management
│   │   ├── cache.py             # Redis caching
│   │   ├── database.py          # PostgreSQL database
│   │   ├── utils.py             # Utility functions
│   │   └── monitoring.py        # Health checks & metrics
│   │
│   ├── analysis/                 # Analysis & extraction
│   │   ├── __init__.py
│   │   ├── extraction.py        # Entity & fact extraction (Phase 11)
│   │   ├── risk_analysis.py     # Risk pattern recognition (Phase 12)
│   │   └── relationship_graph.py # Connection mapping (Phase 13)
│   │
│   ├── validation/               # Source validation
│   │   ├── __init__.py
│   │   └── source_validation.py # Credibility scoring (Phase 14)
│   │
│   ├── nodes/                    # LangGraph workflow nodes
│   │   ├── __init__.py
│   │   ├── search_node.py       # Web search (Tavily)
│   │   ├── analysis_node.py     # AI analysis (Gemini/Perplexity)
│   │   ├── decision_node.py     # Iteration control
│   │   ├── extraction_node.py   # Fact extraction workflow
│   │   ├── risk_node.py         # Risk assessment workflow
│   │   ├── connection_node.py   # Relationship mapping workflow
│   │   └── source_validation_node.py # Source validation workflow
│   │
│   ├── __init__.py               # Package initialization
│   └── agent.py                  # Main research agent
│
├── api/                          # REST API
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── research.py          # Research endpoints
│   │   ├── history.py           # History endpoints
│   │   └── analytics.py         # Analytics endpoints
│   ├── __init__.py
│   ├── main.py                   # FastAPI application
│   ├── auth.py                   # Authentication
│   ├── models.py                 # Pydantic models
│   └── websocket.py              # WebSocket support
│
├── config/                       # Configuration
│   ├── __init__.py
│   └── settings.py               # Environment settings
│
├── tests/                        # Test suite
│   ├── test_api.py              # API tests
│   ├── test_cache.py            # Cache tests
│   ├── test_database.py         # Database tests
│   ├── test_extraction.py       # Extraction tests
│   └── test_phases_13_14.py     # Phase 13-14 tests
│
├── docs/                         # Documentation
│   ├── COMPLETE_DOCUMENTATION.md
│   ├── PHASE10_DYNAMIC_REFINEMENT.md
│   ├── PHASE12_RISK_PATTERN_RECOGNITION.md
│   ├── PHASE13_CONNECTION_MAPPING.md
│   ├── PHASE14_SOURCE_VALIDATION.md
│   └── PHASE13_14_IMPLEMENTATION_SUMMARY.md
│
├── data/                         # Data directory
├── .github/                      # GitHub workflows
├── app.py                        # Streamlit UI
├── docker-compose.yml            # Docker setup
├── Dockerfile                    # Docker image
├── requirements.txt              # Dependencies
├── .env.example                  # Environment template
└── README.md                     # Project README
```

## 🧩 Module Organization

### **src.core** - Infrastructure

Core system components that provide fundamental services.

| Module | Purpose | Key Classes/Functions |
|--------|---------|----------------------|
| `state.py` | Agent state management | `AgentState`, `create_initial_state()` |
| `cache.py` | Redis caching layer | `ResearchCache`, `get_cache_client()` |
| `database.py` | PostgreSQL database | `ResearchDatabase`, `get_db()` |
| `utils.py` | Utility functions | `format_sources()`, `clean_text()` |
| `monitoring.py` | Health & metrics | `MetricsCollector`, `get_health_checker()` |

### **src.analysis** - Analytics & Extraction

Advanced analytical capabilities for research intelligence.

| Module | Purpose | Key Classes |
|--------|---------|-------------|
| `extraction.py` | Entity & fact extraction | `FactExtractor`, `EntityExtractor` |
| `risk_analysis.py` | Risk pattern recognition | `RiskAnalyzer`, `ConflictDetector`, `RedFlagDetector` |
| `relationship_graph.py` | Connection mapping | `ConnectionGraph`, `EntityNode`, `RelationshipEdge` |

**Phases**:
- **Phase 11**: Deep fact extraction with spaCy NER
- **Phase 12**: Risk pattern recognition and red flag detection
- **Phase 13**: Relationship graph building and multi-hop path finding

### **src.validation** - Source Validation

Source credibility assessment and fact validation.

| Module | Purpose | Key Classes |
|--------|---------|-------------|
| `source_validation.py` | Credibility scoring | `EnhancedSourceValidator`, `SourceCredibilityScorer` |

**Phases**:
- **Phase 14**: 5-tier credibility system with 30+ pre-scored domains

### **src.nodes** - LangGraph Workflow

Workflow nodes that orchestrate the research process.

| Node | Purpose | Dependencies |
|------|---------|--------------|
| `search_node.py` | Web search via Tavily | Tavily API, Redis cache |
| `analysis_node.py` | AI-powered analysis | Gemini/Perplexity |
| `decision_node.py` | Iteration control | State evaluation |
| `extraction_node.py` | Fact extraction | Phase 11 extractor |
| `risk_node.py` | Risk assessment | Phase 12 analyzer |
| `connection_node.py` | Relationship mapping | Phase 13 graph |
| `source_validation_node.py` | Source validation | Phase 14 validator |

### **src.agent** - Main Agent

The orchestrator that combines all components into a research workflow.

- `DeepResearchAgent`: Main agent class
- `create_agent()`: Factory function
- `research()`: Convenience function

## 🔄 Workflow Architecture

```
START
  ↓
[SEARCH] ← Dynamic query refinement
  ↓
[VALIDATE SOURCES] (Phase 14) - Optional
  ↓
[EXTRACT] (Phase 11) - Optional
  ↓
[MAP CONNECTIONS] (Phase 13) - Optional
  ↓
[RISK ASSESS] (Phase 12) - Optional
  ↓
[ANALYZE] - AI synthesis
  ↓
[DECIDE] - Continue or end
  ↓
END or loop back to SEARCH
```

## 📦 Import Patterns

### From Core
```python
from src.core.state import AgentState, create_initial_state
from src.core.cache import get_cache_client
from src.core.database import get_db
from src.core.utils import format_sources
from src.core.monitoring import get_health_checker
```

### From Analysis
```python
from src.analysis.extraction import FactExtractor, EntityExtractor
from src.analysis.risk_analysis import RiskAnalyzer
from src.analysis.relationship_graph import ConnectionGraph
```

### From Validation
```python
from src.validation.source_validation import (
    EnhancedSourceValidator,
    SourceCredibilityScorer
)
```

### From Nodes
```python
from src.nodes.search_node import WebSearchNode
from src.nodes.analysis_node import AnalysisNode
from src.nodes.extraction_node import ExtractionNode
```

### From Agent
```python
from src.agent import create_agent, research
```

## 🧪 Testing Structure

| Test File | Coverage |
|-----------|----------|
| `test_api.py` | REST API endpoints |
| `test_cache.py` | Redis caching |
| `test_database.py` | PostgreSQL operations |
| `test_extraction.py` | Entity & fact extraction |
| `test_phases_13_14.py` | Connection mapping & source validation |

## 🚀 Quick Start

### Create Agent
```python
from src.agent import create_agent

agent = create_agent(
    enable_extraction=True,
    enable_connection_mapping=True,
    enable_source_validation=True,
    enable_risk_analysis=True
)
```

### Run Research
```python
results = agent.research(
    "Your research question here",
    max_iterations=3
)
```

### Access Results
```python
# Core results
analysis = results['analysis']
sources = results['sources']

# Phase 11: Extraction
entities = results['aggregated_extraction']['entities']

# Phase 12: Risk
risk_assessment = results['risk_assessment']

# Phase 13: Connections
relationship_graph = results['relationship_graph']

# Phase 14: Validation
source_credibility = results['source_credibility']
```

## 📈 Code Statistics

- **Total Modules**: 16 Python modules
- **Core Infrastructure**: 5 modules
- **Analysis Components**: 3 modules  
- **Validation Components**: 1 module
- **Workflow Nodes**: 7 nodes
- **Test Files**: 5 test suites
- **Documentation**: 6 comprehensive docs

## 🔧 Configuration

Environment variables managed in `.env`:

```env
# API Keys
TAVILY_API_KEY=your_key_here
GEMINI_API_KEY=your_key_here
PERPLEXITY_API_KEY=your_key_here

# Database
DATABASE_URL=postgresql://user:pass@localhost/dbname

# Redis
REDIS_URL=redis://localhost:6379

# Settings
DEFAULT_AI_PROVIDER=gemini  # or "perplexity"
```

## 🎯 Best Practices

1. **Always import from organized modules**:
   - ✅ `from src.core.state import AgentState`
   - ❌ `from src.state import AgentState`

2. **Use factory functions**:
   - ✅ `agent = create_agent(...)`
   - ❌ `agent = DeepResearchAgent(...)`

3. **Enable features selectively**:
   ```python
   # Minimal (fastest)
   agent = create_agent()
   
   # Full analysis (comprehensive)
   agent = create_agent(
       enable_extraction=True,
       enable_connection_mapping=True,
       enable_source_validation=True,
       enable_risk_analysis=True
   )
   ```

4. **Test before production**:
   ```bash
   python -m pytest tests/
   ```

## 🔄 Migration Guide

If updating from old structure:

| Old Import | New Import |
|------------|------------|
| `from src.state import` | `from src.core.state import` |
| `from src.cache import` | `from src.core.cache import` |
| `from src.database import` | `from src.core.database import` |
| `from src.extraction import` | `from src.analysis.extraction import` |
| `from src.risk_analysis import` | `from src.analysis.risk_analysis import` |
| `from src.relationship_graph import` | `from src.analysis.relationship_graph import` |
| `from src.source_validation import` | `from src.validation.source_validation import` |

---

**Last Updated**: Phase 13-14 Implementation (October 2025)
