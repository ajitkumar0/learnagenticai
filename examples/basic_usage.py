"""Basic usage example for JIRA Knowledge Graph Agent."""

from src.agents.jira_knowledge_agent import JiraKnowledgeAgent
from src.config.settings import get_settings


def main():
    """Run basic example."""
    # Initialize the agent
    settings = get_settings()
    agent = JiraKnowledgeAgent(settings)

    # Example 1: List available projects
    print("\n=== Example 1: List Projects ===")
    projects = agent.get_available_projects()
    for project in projects[:5]:  # Show first 5
        print(f"  {project['key']}: {project['name']}")

    # Example 2: Analyze a specific project
    print("\n=== Example 2: Analyze Project ===")
    # Replace 'PROJ' with your actual project key
    project_key = "PROJ"

    kg = agent.run(
        project_key=project_key,
        max_issues=20,  # Limit to 20 issues for testing
        output_format="html",
    )

    print(f"\nGenerated knowledge graph:")
    print(f"  Nodes: {len(kg.nodes)}")
    print(f"  Edges: {len(kg.edges)}")

    # Example 3: Analyze a single issue
    print("\n=== Example 3: Analyze Single Issue ===")
    # Replace with an actual issue key from your JIRA
    issue_key = "PROJ-123"

    resolution = agent.analyze_issue(issue_key)
    if resolution:
        print(f"\nResolution type: {resolution.resolution_type.value}")
        print(f"Confidence: {resolution.confidence_score:.2f}")
        print(f"Technologies: {', '.join(resolution.technologies)}")


if __name__ == "__main__":
    main()
