"""Advanced usage examples for JIRA Knowledge Graph Agent."""

from src.agents.jira_knowledge_agent import JiraKnowledgeAgent
from src.config.settings import get_settings
from src.integrations.jira_client import JiraClient
from src.tools.resolution_extractor import ResolutionExtractor
from src.tools.graph_builder import GraphBuilder


def example_custom_jql():
    """Example: Use custom JQL query."""
    print("\n=== Custom JQL Query Example ===")

    agent = JiraKnowledgeAgent()

    # Custom JQL to find specific issues
    jql = """
        project = PROJ
        AND resolution is not EMPTY
        AND created >= -90d
        AND labels in (production-issue, critical)
        ORDER BY updated DESC
    """

    kg = agent.run(jql=jql, max_issues=50, output_format="html")

    print(f"Knowledge graph stats:")
    print(f"  Total nodes: {len(kg.nodes)}")
    print(f"  Total edges: {len(kg.edges)}")

    # Analyze node types
    from collections import Counter
    node_types = Counter(node.node_type.value for node in kg.nodes)
    print(f"\nNode type distribution:")
    for node_type, count in node_types.most_common():
        print(f"  {node_type}: {count}")


def example_batch_processing():
    """Example: Process issues in batches."""
    print("\n=== Batch Processing Example ===")

    settings = get_settings()
    jira_client = JiraClient(settings)
    extractor = ResolutionExtractor(settings)
    graph_builder = GraphBuilder()

    # Fetch issues for multiple projects
    projects = ["PROJ1", "PROJ2", "PROJ3"]
    all_resolutions = []

    for project in projects:
        print(f"\nProcessing project: {project}")
        issues = jira_client.search_resolved_issues(project_key=project, max_results=20)

        resolutions = extractor.extract_batch(issues)
        all_resolutions.extend(resolutions)
        print(f"  Extracted {len(resolutions)} resolutions")

    # Build combined knowledge graph
    kg = graph_builder.build_from_resolutions(all_resolutions)
    print(f"\nCombined knowledge graph:")
    print(f"  Nodes: {len(kg.nodes)}")
    print(f"  Edges: {len(kg.edges)}")

    # Save multiple formats
    output_dir = settings.knowledge_graph_output_dir
    graph_builder.save_visualization(output_dir / "combined.html", format="html")
    graph_builder.save_visualization(output_dir / "combined.png", format="png")
    graph_builder.save_visualization(output_dir / "combined.graphml", format="graphml")

    print(f"\nSaved visualizations to: {output_dir}")


def example_resolution_analysis():
    """Example: Analyze resolution patterns."""
    print("\n=== Resolution Analysis Example ===")

    agent = JiraKnowledgeAgent()

    # Get issues from last 30 days
    jql = "resolution is not EMPTY AND updated >= -30d ORDER BY updated DESC"
    issues = agent.jira_client.get_issues(jql=jql, max_results=100)

    # Extract resolutions
    resolutions = agent.extractor.extract_batch(issues)

    # Analyze patterns
    from collections import Counter

    # Resolution types
    res_types = Counter(r.resolution_type.value for r in resolutions)
    print("\nResolution types:")
    for res_type, count in res_types.most_common():
        print(f"  {res_type}: {count}")

    # Most common technologies
    all_techs = [tech for r in resolutions for tech in r.technologies]
    tech_counter = Counter(all_techs)
    print("\nTop 10 technologies:")
    for tech, count in tech_counter.most_common(10):
        print(f"  {tech}: {count}")

    # Most common components
    all_components = [comp for r in resolutions for comp in r.related_components]
    comp_counter = Counter(all_components)
    print("\nTop 10 components:")
    for comp, count in comp_counter.most_common(10):
        print(f"  {comp}: {count}")

    # Average confidence by resolution type
    print("\nAverage confidence by type:")
    for res_type in res_types.keys():
        type_resolutions = [r for r in resolutions if r.resolution_type.value == res_type]
        avg_confidence = sum(r.confidence_score for r in type_resolutions) / len(
            type_resolutions
        )
        print(f"  {res_type}: {avg_confidence:.2f}")


def example_graph_analysis():
    """Example: Analyze the knowledge graph structure."""
    print("\n=== Graph Analysis Example ===")

    agent = JiraKnowledgeAgent()
    kg = agent.run(max_issues=50, output_format="html")

    # Export to NetworkX for analysis
    G = agent.graph_builder.export_to_networkx()

    import networkx as nx

    print(f"\nGraph statistics:")
    print(f"  Nodes: {G.number_of_nodes()}")
    print(f"  Edges: {G.number_of_edges()}")
    print(f"  Density: {nx.density(G):.4f}")

    # Find most connected nodes
    degree_centrality = nx.degree_centrality(G)
    top_nodes = sorted(degree_centrality.items(), key=lambda x: x[1], reverse=True)[:10]

    print(f"\nTop 10 most connected nodes:")
    for node_id, centrality in top_nodes:
        node = kg.get_node(node_id)
        if node:
            print(f"  {node.label} ({node.node_type.value}): {centrality:.3f}")

    # Find strongly connected components
    if G.number_of_nodes() > 0:
        # Convert to undirected for component analysis
        G_undirected = G.to_undirected()
        components = list(nx.connected_components(G_undirected))
        print(f"\nNumber of connected components: {len(components)}")
        print(f"Largest component size: {len(max(components, key=len))}")


if __name__ == "__main__":
    # Run examples
    example_custom_jql()
    example_batch_processing()
    example_resolution_analysis()
    example_graph_analysis()
