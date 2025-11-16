# JIRA Knowledge Graph Agent

An AI-powered agent that automatically builds knowledge graphs from JIRA issue resolutions using Claude AI. This tool analyzes JIRA tickets, extracts structured resolution information from comments, and creates interactive knowledge graphs to visualize patterns, relationships, and insights.

## Features

- **Automated Issue Analysis**: Fetches JIRA issues using JQL queries or project filters
- **AI-Powered Extraction**: Uses Claude AI to extract structured resolution information from issue comments
- **Knowledge Graph Generation**: Builds comprehensive knowledge graphs showing relationships between:
  - Issues and their resolutions
  - Root causes and solutions
  - Components and technologies
  - Related issues and duplicates
  - Keywords and patterns
- **Multiple Output Formats**: Export graphs as interactive HTML, static PNG, or GraphML for further analysis
- **JIRA Cloud & Datacenter Support**: Works with both JIRA Cloud (API tokens) and JIRA Datacenter (basic auth)
- **Rich CLI Interface**: Beautiful terminal output with progress tracking and summaries

## Architecture

```
┌─────────────────┐
│   JIRA API      │
│  (Datacenter)   │
└────────┬────────┘
         │
         ↓
┌─────────────────────────────────────────────────────┐
│         JIRA Knowledge Graph Agent                   │
│                                                       │
│  ┌──────────────┐  ┌──────────────┐  ┌────────────┐ │
│  │ JIRA Client  │→│  Resolution  │→│   Graph    │ │
│  │              │  │  Extractor   │  │  Builder   │ │
│  │  - Fetch     │  │  (Claude AI) │  │            │ │
│  │  - Parse     │  │              │  │  - Nodes   │ │
│  │  - Filter    │  │  - Analyze   │  │  - Edges   │ │
│  └──────────────┘  │  - Extract   │  │  - Export  │ │
│                    └──────────────┘  └────────────┘ │
└─────────────────────────────────────────────────────┘
         │
         ↓
┌─────────────────────────────────────────────────────┐
│         Knowledge Graph Outputs                      │
│                                                       │
│  📊 Interactive HTML  🖼️  Static PNG  📋 GraphML    │
└─────────────────────────────────────────────────────┘
```

## Installation

### Prerequisites

- Python 3.10 or higher
- Access to a JIRA instance (Cloud or Datacenter)
- Anthropic API key for Claude

### Setup

1. **Clone the repository**:
```bash
git clone <repository-url>
cd learnagenticai
```

2. **Create and activate virtual environment**:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**:
```bash
pip install -r requirements.txt
```

4. **Configure environment variables**:
```bash
cp .env.example .env
```

Edit `.env` file with your credentials:

**For JIRA Cloud**:
```env
JIRA_SERVER=https://your-domain.atlassian.net
JIRA_EMAIL=your-email@example.com
JIRA_API_TOKEN=your_api_token

ANTHROPIC_API_KEY=your_anthropic_api_key
```

**For JIRA Datacenter**:
```env
JIRA_SERVER=https://your-jira-datacenter.com
JIRA_USERNAME=your_username
JIRA_PASSWORD=your_password

ANTHROPIC_API_KEY=your_anthropic_api_key
```

## Usage

### Command Line Interface

**List available projects**:
```bash
python -m src.main --list-projects
```

**Analyze a specific project**:
```bash
python -m src.main --project PROJ --max-issues 50
```

**Use custom JQL query**:
```bash
python -m src.main --jql "project = PROJ AND resolution is not EMPTY AND created >= -30d"
```

**Analyze a single issue**:
```bash
python -m src.main --issue PROJ-123
```

**Specify output format**:
```bash
python -m src.main --project PROJ --output-format png
```

### Python API

**Basic usage**:
```python
from src.agents.jira_knowledge_agent import JiraKnowledgeAgent

# Initialize agent
agent = JiraKnowledgeAgent()

# Build knowledge graph for a project
kg = agent.run(
    project_key="PROJ",
    max_issues=100,
    output_format="html"
)

print(f"Generated graph with {len(kg.nodes)} nodes and {len(kg.edges)} edges")
```

**Analyze single issue**:
```python
resolution = agent.analyze_issue("PROJ-123")
if resolution:
    print(f"Resolution type: {resolution.resolution_type.value}")
    print(f"Confidence: {resolution.confidence_score}")
    print(f"Technologies: {resolution.technologies}")
```

**Custom JQL query**:
```python
kg = agent.run(
    jql="project = PROJ AND labels = production-issue",
    max_issues=50
)
```

See `examples/` directory for more usage patterns.

## Output Examples

The agent generates three types of outputs:

1. **Interactive HTML** (`knowledge_graph_YYYYMMDD_HHMMSS.html`):
   - Interactive visualization with zoom, pan, and physics simulation
   - Hover over nodes to see details
   - Color-coded by entity type

2. **Static PNG** (`knowledge_graph_YYYYMMDD_HHMMSS.png`):
   - High-resolution static image
   - Useful for reports and documentation

3. **GraphML** (`knowledge_graph_YYYYMMDD_HHMMSS.graphml`):
   - Machine-readable format
   - Import into tools like Gephi, Neo4j, or NetworkX for further analysis

All outputs are saved to `./output/graphs/` directory by default.

## Data Models

### Resolution Types

The agent classifies resolutions into these types:
- `bug_fix`: Bug fixes and patches
- `configuration_change`: Configuration or settings changes
- `code_change`: Code modifications or refactoring
- `workaround`: Temporary workarounds
- `documentation`: Documentation updates
- `third_party`: Third-party vendor issues
- `wont_fix`: Won't fix resolutions
- `duplicate`: Duplicate issues
- `other`: Other resolution types

### Knowledge Graph Entities

**Node Types**:
- `issue`: JIRA issues
- `component`: System components
- `technology`: Technologies and frameworks
- `root_cause`: Identified root causes
- `solution`: Solution steps
- `keyword`: Important keywords

**Edge Types**:
- `affects`: Issue affects component
- `relates_to`: General relationship
- `solved_by`: Issue solved by solution
- `caused_by`: Issue caused by root cause
- `uses`: Issue uses technology
- `similar_to`: Issues are similar
- `duplicate_of`: Issue is duplicate

## Configuration

Configure the agent via environment variables in `.env`:

| Variable | Description | Default |
|----------|-------------|---------|
| `JIRA_SERVER` | JIRA server URL | Required |
| `JIRA_EMAIL` | JIRA email (Cloud) | - |
| `JIRA_API_TOKEN` | API token (Cloud) | - |
| `JIRA_USERNAME` | Username (Datacenter) | - |
| `JIRA_PASSWORD` | Password (Datacenter) | - |
| `ANTHROPIC_API_KEY` | Anthropic API key | Required |
| `MAX_ISSUES_PER_BATCH` | Max issues per batch | 50 |
| `KNOWLEDGE_GRAPH_OUTPUT_DIR` | Output directory | ./output/graphs |
| `LOG_LEVEL` | Logging level | INFO |

## Advanced Features

### Batch Processing Multiple Projects

```python
from src.integrations.jira_client import JiraClient
from src.tools.resolution_extractor import ResolutionExtractor
from src.tools.graph_builder import GraphBuilder
from src.config.settings import get_settings

settings = get_settings()
jira_client = JiraClient(settings)
extractor = ResolutionExtractor(settings)
graph_builder = GraphBuilder()

# Process multiple projects
projects = ["PROJ1", "PROJ2", "PROJ3"]
all_resolutions = []

for project in projects:
    issues = jira_client.search_resolved_issues(project_key=project)
    resolutions = extractor.extract_batch(issues)
    all_resolutions.extend(resolutions)

# Build combined graph
kg = graph_builder.build_from_resolutions(all_resolutions)
```

### Graph Analysis with NetworkX

```python
import networkx as nx

# Export to NetworkX
G = agent.graph_builder.export_to_networkx()

# Analyze centrality
degree_centrality = nx.degree_centrality(G)
betweenness = nx.betweenness_centrality(G)

# Find communities
communities = nx.community.greedy_modularity_communities(G.to_undirected())

# Analyze paths
# Find shortest path between two issues
path = nx.shortest_path(G, "PROJ-1", "PROJ-10")
```

## Testing

Run tests with pytest:

```bash
pytest tests/
```

Run with coverage:

```bash
pytest --cov=src tests/
```

## Project Structure

```
learnagenticai/
├── src/
│   ├── agents/              # Main agent orchestrator
│   ├── config/              # Configuration and settings
│   ├── integrations/        # JIRA API client
│   ├── models/              # Data models (Pydantic)
│   ├── tools/               # Resolution extractor & graph builder
│   └── main.py              # CLI entry point
├── tests/                   # Unit tests
├── examples/                # Usage examples
├── output/graphs/           # Generated knowledge graphs
├── requirements.txt         # Python dependencies
├── pyproject.toml          # Project metadata
└── README.md               # This file
```

## Troubleshooting

**JIRA connection issues**:
- Verify your JIRA server URL is correct
- For JIRA Cloud: Ensure you're using email + API token (not password)
- For JIRA Datacenter: Ensure you're using username + password
- Check network connectivity to JIRA server

**Low confidence scores**:
- Issues with few comments may have low confidence
- Ensure issues have detailed resolution information
- The agent filters out resolutions with confidence < 0.3

**Empty knowledge graphs**:
- Check your JQL query returns results
- Ensure issues have comments and resolution information
- Try increasing `max_issues` parameter

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Make your changes with tests
4. Submit a pull request

## License

MIT License - see LICENSE file for details

## Acknowledgments

- Built with [Claude](https://www.anthropic.com/claude) by Anthropic
- JIRA integration via [jira-python](https://github.com/pycontribs/jira)
- Graph visualization with [NetworkX](https://networkx.org/) and [PyVis](https://pyvis.readthedocs.io/)
