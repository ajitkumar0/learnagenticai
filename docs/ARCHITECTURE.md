# Architecture Documentation

## Overview

The JIRA Knowledge Graph Agent is designed with a modular architecture that separates concerns across different layers:

1. **Integration Layer**: Handles external API communication (JIRA)
2. **Processing Layer**: Extracts and analyzes data using AI
3. **Knowledge Layer**: Builds and manages knowledge graphs
4. **Presentation Layer**: Visualizes and exports results

## System Components

### 1. Configuration Layer (`src/config/`)

**Purpose**: Centralized configuration management

**Components**:
- `settings.py`: Pydantic-based settings with environment variable loading
- Supports both JIRA Cloud and Datacenter configurations
- Type-safe configuration with validation

**Key Features**:
- Environment-based configuration
- Settings caching with `@lru_cache`
- Automatic output directory creation
- Support for multiple JIRA authentication methods

### 2. Data Models (`src/models/`)

**Purpose**: Type-safe data structures

**Components**:
- `schemas.py`: Pydantic models for all data structures

**Key Models**:
- `JiraIssue`: Represents JIRA issues with all metadata
- `JiraComment`: Individual comments on issues
- `Resolution`: Extracted resolution information
- `KnowledgeGraph`: Complete graph structure with nodes and edges
- `KnowledgeNode`: Individual graph nodes with types
- `KnowledgeEdge`: Graph edges with relationships

**Design Decisions**:
- Using Pydantic for validation and serialization
- Enums for constrained values (ResolutionType, NodeType, EdgeType)
- Nested models for complex relationships
- Confidence scores for ML outputs

### 3. Integration Layer (`src/integrations/`)

**Purpose**: External API communication

**Components**:
- `jira_client.py`: JIRA API client wrapper

**Key Features**:
- Automatic authentication based on configuration
- Retry logic with exponential backoff (using `tenacity`)
- JQL query support
- Batch fetching with pagination
- Comprehensive error handling
- Issue parsing and normalization

**API Methods**:
- `get_issues(jql)`: Fetch issues by JQL query
- `get_issue_by_key(key)`: Fetch single issue
- `search_resolved_issues(project)`: Find resolved issues with comments
- `get_projects()`: List available projects

### 4. Processing Layer (`src/tools/`)

**Purpose**: Data extraction and transformation

**Components**:

#### Resolution Extractor (`resolution_extractor.py`)

**Purpose**: Extract structured resolution data using Claude AI

**Process**:
1. Build context from issue and comments
2. Send to Claude with specialized system prompt
3. Parse structured JSON response
4. Validate and create Resolution objects

**Key Features**:
- Structured extraction using JSON schema
- Confidence scoring
- Comprehensive context building
- Error handling and logging
- Batch processing support

**Extraction Schema**:
```json
{
  "resolution_type": "bug_fix|configuration_change|...",
  "resolution_description": "...",
  "root_cause": "...",
  "solution_steps": ["..."],
  "related_components": ["..."],
  "related_issues": ["..."],
  "technologies": ["..."],
  "keywords": ["..."],
  "confidence_score": 0.0-1.0
}
```

#### Graph Builder (`graph_builder.py`)

**Purpose**: Build knowledge graphs from resolutions

**Process**:
1. Create nodes for each entity type
2. Create edges for relationships
3. Calculate similarity between issues
4. Export to various formats

**Key Features**:
- Automatic node deduplication
- Similarity edge creation using Jaccard similarity
- Multiple export formats (NetworkX, HTML, PNG, GraphML)
- Interactive visualizations with PyVis
- Static visualizations with Matplotlib

**Similarity Algorithm**:
```python
similarity = 0.4 * component_similarity
           + 0.4 * technology_similarity
           + 0.2 * keyword_similarity
           + 0.1 * (same_resolution_type ? 1 : 0)
```

### 5. Agent Layer (`src/agents/`)

**Purpose**: Orchestrate the entire workflow

**Components**:
- `jira_knowledge_agent.py`: Main agent orchestrator

**Workflow**:
```
1. Fetch Issues (JIRA API)
   ↓
2. Extract Resolutions (Claude AI)
   ↓
3. Build Knowledge Graph
   ↓
4. Save Visualizations
   ↓
5. Return Results
```

**Key Features**:
- Rich CLI output with progress tracking
- Summary tables for issues and resolutions
- Error handling and logging
- Support for single issue analysis
- Batch processing

### 6. CLI Layer (`src/main.py`)

**Purpose**: Command-line interface

**Features**:
- Argument parsing
- Project listing
- Single issue analysis
- Batch processing
- Multiple output formats

## Data Flow

```
┌─────────────────┐
│  User Input     │
│  (CLI/API)      │
└────────┬────────┘
         │
         ↓
┌─────────────────────────┐
│  JiraKnowledgeAgent     │
│  - Validate input       │
│  - Initialize components│
└────────┬────────────────┘
         │
         ↓
┌─────────────────────────┐
│  JiraClient             │
│  - Fetch issues via API │
│  - Parse raw data       │
│  - Return JiraIssue[]   │
└────────┬────────────────┘
         │
         ↓
┌─────────────────────────┐
│  ResolutionExtractor    │
│  - Build context        │
│  - Call Claude API      │
│  - Parse responses      │
│  - Return Resolution[]  │
└────────┬────────────────┘
         │
         ↓
┌─────────────────────────┐
│  GraphBuilder           │
│  - Create nodes         │
│  - Create edges         │
│  - Calculate similarity │
│  - Return KnowledgeGraph│
└────────┬────────────────┘
         │
         ↓
┌─────────────────────────┐
│  Export/Visualization   │
│  - HTML (PyVis)         │
│  - PNG (Matplotlib)     │
│  - GraphML (NetworkX)   │
└────────┬────────────────┘
         │
         ↓
┌─────────────────────────┐
│  Output Files           │
│  - Interactive HTML     │
│  - Static images        │
│  - Graph data           │
└─────────────────────────┘
```

## Design Patterns

### 1. Dependency Injection

Components receive dependencies through constructors:
```python
class JiraKnowledgeAgent:
    def __init__(self, settings: Optional[Settings] = None):
        self.settings = settings or get_settings()
        self.jira_client = JiraClient(self.settings)
        self.extractor = ResolutionExtractor(self.settings)
```

Benefits:
- Easier testing with mocks
- Flexible configuration
- Clear dependencies

### 2. Builder Pattern

GraphBuilder incrementally constructs knowledge graphs:
```python
builder = GraphBuilder()
kg = builder.build_from_resolutions(resolutions)
```

### 3. Repository Pattern

JiraClient abstracts JIRA API access:
```python
client = JiraClient(settings)
issues = client.get_issues(jql="...")
```

### 4. Strategy Pattern

Multiple export formats via strategy selection:
```python
graph_builder.save_visualization(path, format="html")  # HTML strategy
graph_builder.save_visualization(path, format="png")   # PNG strategy
```

## Error Handling Strategy

### 1. Retry Logic

JIRA API calls use exponential backoff:
```python
@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
def get_issues(self, jql: str):
    ...
```

### 2. Graceful Degradation

- Low confidence resolutions are filtered (threshold: 0.3)
- Failed extractions don't stop the entire batch
- Missing fields use sensible defaults

### 3. Logging

Comprehensive logging at all levels:
- INFO: Progress and success
- WARNING: Skipped items
- ERROR: Failures with context

## Performance Considerations

### 1. Batch Processing

Issues are processed in configurable batches:
- Default: 50 issues per batch
- Configurable via `MAX_ISSUES_PER_BATCH`

### 2. API Rate Limiting

- Retry logic prevents rate limit issues
- Exponential backoff reduces server load

### 3. Memory Management

- Streaming processing for large datasets
- Results written to disk incrementally

### 4. Caching

- Settings cached with `@lru_cache`
- Graph structures optimized with NetworkX

## Security Considerations

### 1. Credential Management

- Environment variables for sensitive data
- No credentials in code
- `.env` file gitignored

### 2. Input Validation

- Pydantic validates all data structures
- JQL queries parameterized
- Output paths validated

### 3. API Security

- HTTPS for JIRA connections
- API tokens preferred over passwords
- Basic auth for datacenter instances

## Extensibility Points

### 1. Adding New Resolution Types

Edit `ResolutionType` enum in `models/schemas.py`:
```python
class ResolutionType(str, Enum):
    NEW_TYPE = "new_type"
```

### 2. Adding New Node Types

Edit `NodeType` enum and update graph builder:
```python
class NodeType(str, Enum):
    NEW_NODE = "new_node"
```

### 3. Custom Similarity Algorithms

Override `_calculate_similarity` in GraphBuilder:
```python
def _calculate_similarity(self, res1, res2):
    # Custom logic
    return score
```

### 4. Additional Export Formats

Add new methods to GraphBuilder:
```python
def _save_custom_format(self, output_path):
    # Export logic
```

## Testing Strategy

### Unit Tests

- Test individual components in isolation
- Mock external dependencies (JIRA, Claude)
- Validate data transformations

### Integration Tests

- Test component interactions
- Use test JIRA instance
- Validate end-to-end flow

### Example Test

```python
def test_build_graph(sample_resolutions):
    builder = GraphBuilder()
    kg = builder.build_from_resolutions(sample_resolutions)

    assert len(kg.nodes) > 0
    assert len(kg.edges) > 0
```

## Future Enhancements

1. **Real-time Updates**: Watch for new JIRA issues
2. **Graph Persistence**: Save/load graphs from database
3. **Advanced Analytics**: Time series analysis, trend detection
4. **Multi-LLM Support**: Support for different AI models
5. **Web UI**: Interactive web interface for exploration
6. **Export to Graph Databases**: Neo4j, Amazon Neptune
7. **Incremental Updates**: Update existing graphs with new issues
8. **Custom Workflows**: User-defined extraction rules
