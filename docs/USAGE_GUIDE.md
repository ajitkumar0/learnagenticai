# Usage Guide

This guide provides detailed instructions for using the JIRA Knowledge Graph Agent.

## Table of Contents

1. [Getting Started](#getting-started)
2. [Configuration](#configuration)
3. [Basic Usage](#basic-usage)
4. [Advanced Usage](#advanced-usage)
5. [Understanding Output](#understanding-output)
6. [Best Practices](#best-practices)
7. [Troubleshooting](#troubleshooting)

## Getting Started

### Initial Setup

1. **Install dependencies**:
   ```bash
   make install
   # or
   pip install -r requirements.txt
   ```

2. **Configure credentials**:
   ```bash
   cp .env.example .env
   # Edit .env with your credentials
   ```

3. **Verify connection**:
   ```bash
   make list-projects
   # or
   python -m src.main --list-projects
   ```

### JIRA Credentials Setup

#### For JIRA Cloud

1. Generate an API token:
   - Go to https://id.atlassian.com/manage-profile/security/api-tokens
   - Click "Create API token"
   - Copy the token

2. Configure `.env`:
   ```env
   JIRA_SERVER=https://your-domain.atlassian.net
   JIRA_EMAIL=your-email@example.com
   JIRA_API_TOKEN=your_generated_token
   ```

#### For JIRA Datacenter

Configure `.env`:
```env
JIRA_SERVER=https://jira.your-company.com
JIRA_USERNAME=your_username
JIRA_PASSWORD=your_password
```

### Anthropic API Setup

1. Get API key from https://console.anthropic.com/
2. Add to `.env`:
   ```env
   ANTHROPIC_API_KEY=sk-ant-...
   ```

## Configuration

### Environment Variables

| Variable | Required | Description | Default |
|----------|----------|-------------|---------|
| `JIRA_SERVER` | Yes | JIRA instance URL | - |
| `JIRA_EMAIL` | Cloud only | Email for JIRA Cloud | - |
| `JIRA_API_TOKEN` | Cloud only | API token for Cloud | - |
| `JIRA_USERNAME` | DC only | Username for Datacenter | - |
| `JIRA_PASSWORD` | DC only | Password for Datacenter | - |
| `ANTHROPIC_API_KEY` | Yes | Anthropic API key | - |
| `MAX_ISSUES_PER_BATCH` | No | Max issues per batch | 50 |
| `KNOWLEDGE_GRAPH_OUTPUT_DIR` | No | Output directory | ./output/graphs |
| `LOG_LEVEL` | No | Logging level | INFO |

### Advanced Configuration

Edit `src/config/settings.py` for:
- Model selection (default: `claude-sonnet-4-5-20250929`)
- Temperature settings (default: 0.1)
- Max tokens (default: 4096)

## Basic Usage

### Command Line Interface

#### List Projects

```bash
python -m src.main --list-projects
```

Output:
```
Available JIRA Projects:
  • PROJ: Project Name
  • DEV: Development Project
  • OPS: Operations
```

#### Analyze a Project

```bash
python -m src.main --project PROJ --max-issues 50
```

This will:
1. Fetch up to 50 resolved issues from project PROJ
2. Extract resolutions using AI
3. Build knowledge graph
4. Save HTML visualization

#### Analyze Single Issue

```bash
python -m src.main --issue PROJ-123
```

Displays:
- Resolution type
- Confidence score
- Root cause
- Solution steps
- Related technologies
- Related components

#### Custom JQL Query

```bash
python -m src.main --jql "project = PROJ AND created >= -30d AND resolution is not EMPTY"
```

### Python API

#### Basic Example

```python
from src.agents.jira_knowledge_agent import JiraKnowledgeAgent

# Initialize
agent = JiraKnowledgeAgent()

# Build knowledge graph
kg = agent.run(project_key="PROJ", max_issues=100)

# Access results
print(f"Nodes: {len(kg.nodes)}")
print(f"Edges: {len(kg.edges)}")
```

#### Analyze Single Issue

```python
resolution = agent.analyze_issue("PROJ-123")

if resolution:
    print(f"Type: {resolution.resolution_type.value}")
    print(f"Confidence: {resolution.confidence_score:.2f}")
    print(f"Description: {resolution.resolution_description}")
    print(f"Technologies: {', '.join(resolution.technologies)}")
```

#### Custom Processing

```python
from src.integrations.jira_client import JiraClient
from src.tools.resolution_extractor import ResolutionExtractor
from src.tools.graph_builder import GraphBuilder
from src.config.settings import get_settings

settings = get_settings()

# Fetch issues
jira = JiraClient(settings)
issues = jira.get_issues(jql="your custom query")

# Extract resolutions
extractor = ResolutionExtractor(settings)
resolutions = extractor.extract_batch(issues)

# Build graph
builder = GraphBuilder()
kg = builder.build_from_resolutions(resolutions)

# Export
builder.save_visualization(Path("my_graph.html"), format="html")
```

## Advanced Usage

### Filtering by Date Range

```bash
python -m src.main --jql "resolution is not EMPTY AND created >= -90d ORDER BY updated DESC"
```

### Filtering by Labels

```bash
python -m src.main --jql "project = PROJ AND labels in (production-issue, high-priority)"
```

### Multiple Output Formats

```bash
# HTML (interactive)
python -m src.main --project PROJ --output-format html

# PNG (static image)
python -m src.main --project PROJ --output-format png

# GraphML (for analysis tools)
python -m src.main --project PROJ --output-format graphml
```

### Batch Processing Multiple Projects

```python
from src.config.settings import get_settings
from src.integrations.jira_client import JiraClient
from src.tools.resolution_extractor import ResolutionExtractor
from src.tools.graph_builder import GraphBuilder

settings = get_settings()
jira = JiraClient(settings)
extractor = ResolutionExtractor(settings)
builder = GraphBuilder()

projects = ["PROJ1", "PROJ2", "PROJ3"]
all_resolutions = []

for project in projects:
    print(f"Processing {project}...")
    issues = jira.search_resolved_issues(project_key=project, max_results=50)
    resolutions = extractor.extract_batch(issues)
    all_resolutions.extend(resolutions)

kg = builder.build_from_resolutions(all_resolutions)
builder.save_visualization(settings.knowledge_graph_output_dir / "combined.html")
```

### Analyzing Resolution Patterns

```python
from collections import Counter

agent = JiraKnowledgeAgent()
issues = agent.jira_client.get_issues(
    jql="resolution is not EMPTY AND updated >= -30d",
    max_results=200
)

resolutions = agent.extractor.extract_batch(issues)

# Count by type
types = Counter(r.resolution_type.value for r in resolutions)
print("Resolution types:", dict(types))

# Most common technologies
techs = Counter(tech for r in resolutions for tech in r.technologies)
print("Top technologies:", techs.most_common(10))

# Average confidence by type
for res_type in types.keys():
    matching = [r for r in resolutions if r.resolution_type.value == res_type]
    avg = sum(r.confidence_score for r in matching) / len(matching)
    print(f"{res_type}: {avg:.2f} confidence")
```

### Graph Analysis with NetworkX

```python
import networkx as nx

agent = JiraKnowledgeAgent()
kg = agent.run(project_key="PROJ")

# Export to NetworkX
G = agent.graph_builder.export_to_networkx()

# Calculate metrics
print(f"Density: {nx.density(G):.4f}")
print(f"Connected components: {nx.number_connected_components(G.to_undirected())}")

# Find most central nodes
centrality = nx.degree_centrality(G)
top_nodes = sorted(centrality.items(), key=lambda x: x[1], reverse=True)[:10]

for node_id, score in top_nodes:
    node = kg.get_node(node_id)
    print(f"{node.label}: {score:.3f}")

# Find communities
communities = nx.community.greedy_modularity_communities(G.to_undirected())
print(f"Found {len(communities)} communities")
```

## Understanding Output

### HTML Visualization

The interactive HTML file includes:
- **Color-coded nodes** by type:
  - Red: Issues
  - Light blue: Components
  - Light green: Technologies
  - Orange: Root causes
  - Green: Solutions
  - Purple: Keywords

- **Interactive features**:
  - Zoom in/out with mouse wheel
  - Pan by dragging
  - Click nodes to see details
  - Physics simulation for layout

### GraphML Export

Import into analysis tools:

**Gephi**:
```
File → Open → Select .graphml file
```

**Neo4j**:
```cypher
CALL apoc.import.graphml("file.graphml", {})
```

**NetworkX**:
```python
import networkx as nx
G = nx.read_graphml("knowledge_graph.graphml")
```

### Resolution Confidence Scores

| Score Range | Interpretation |
|-------------|----------------|
| 0.8 - 1.0 | High confidence - clear resolution |
| 0.5 - 0.8 | Medium confidence - good information |
| 0.3 - 0.5 | Low confidence - limited information |
| < 0.3 | Very low - filtered out |

## Best Practices

### 1. Start Small

Begin with a small dataset:
```bash
python -m src.main --project PROJ --max-issues 10
```

### 2. Use Specific JQL Queries

Target specific issue types:
```bash
python -m src.main --jql "project = PROJ AND issuetype = Bug AND resolution is not EMPTY"
```

### 3. Filter by Date

Focus on recent issues for current insights:
```bash
python -m src.main --jql "created >= -30d AND resolution is not EMPTY"
```

### 4. Check Issue Quality

Ensure issues have:
- Detailed descriptions
- Comments explaining resolution
- Proper component and label tagging

### 5. Batch Processing

For large datasets, process in batches:
```python
batch_size = 50
for i in range(0, total_issues, batch_size):
    # Process batch
    pass
```

### 6. Monitor API Usage

- JIRA API has rate limits
- Claude API has token limits
- Use appropriate batch sizes

### 7. Regular Updates

Run periodically to keep graph updated:
```bash
# Daily cron job
0 2 * * * cd /path/to/project && python -m src.main --jql "updated >= -1d"
```

## Troubleshooting

### Connection Issues

**Problem**: Cannot connect to JIRA

**Solutions**:
1. Verify JIRA_SERVER URL is correct
2. Check network connectivity
3. Verify credentials are valid
4. Check firewall/proxy settings

### No Issues Found

**Problem**: Query returns 0 issues

**Solutions**:
1. Test JQL in JIRA web interface
2. Verify project key is correct
3. Check you have permissions
4. Ensure issues exist with resolutions

### Low Confidence Scores

**Problem**: All resolutions filtered out

**Solutions**:
1. Check issue quality (need detailed comments)
2. Lower threshold in code (default: 0.3)
3. Ensure issues are actually resolved
4. Check comment content is substantial

### Import Errors

**Problem**: Module import failures

**Solutions**:
```bash
# Reinstall dependencies
pip install -r requirements.txt --upgrade

# Check Python version
python --version  # Should be 3.10+

# Verify installation
python -c "import anthropic; import jira; print('OK')"
```

### Memory Issues

**Problem**: Out of memory with large datasets

**Solutions**:
1. Reduce batch size
2. Process projects separately
3. Use streaming/incremental processing
4. Increase system memory

### Visualization Issues

**Problem**: Graph too large/cluttered

**Solutions**:
1. Filter to specific issue types
2. Limit to recent issues
3. Focus on high-confidence resolutions
4. Export to GraphML and use specialized tools (Gephi)

### API Rate Limits

**Problem**: Hit JIRA/Anthropic rate limits

**Solutions**:
1. Reduce batch size
2. Add delays between requests
3. Use retry logic (already implemented)
4. Contact provider for limit increase

## Getting Help

- Check logs in console (INFO level by default)
- Enable DEBUG logging: `LOG_LEVEL=DEBUG` in `.env`
- Review examples in `examples/` directory
- Check documentation in `docs/`
- Review architecture in `docs/ARCHITECTURE.md`
