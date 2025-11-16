"""Main entry point for JIRA Knowledge Graph Agent."""

import argparse
import sys
from pathlib import Path

from rich.console import Console

from .agents.jira_knowledge_agent import JiraKnowledgeAgent
from .config.settings import get_settings

console = Console()


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="JIRA Knowledge Graph Agent - Build knowledge graphs from issue resolutions"
    )

    parser.add_argument(
        "--project",
        "-p",
        type=str,
        help="JIRA project key to analyze (e.g., 'PROJ')",
    )

    parser.add_argument(
        "--jql",
        "-j",
        type=str,
        help="Custom JQL query to fetch issues",
    )

    parser.add_argument(
        "--max-issues",
        "-m",
        type=int,
        help="Maximum number of issues to process",
    )

    parser.add_argument(
        "--issue",
        "-i",
        type=str,
        help="Analyze a single issue by key (e.g., 'PROJ-123')",
    )

    parser.add_argument(
        "--output-format",
        "-o",
        type=str,
        choices=["html", "png", "graphml"],
        default="html",
        help="Output format for visualization (default: html)",
    )

    parser.add_argument(
        "--list-projects",
        "-l",
        action="store_true",
        help="List available JIRA projects and exit",
    )

    args = parser.parse_args()

    try:
        # Load settings
        settings = get_settings()
        agent = JiraKnowledgeAgent(settings)

        # List projects
        if args.list_projects:
            console.print("\n[bold cyan]Available JIRA Projects:[/bold cyan]")
            projects = agent.get_available_projects()
            for project in projects:
                console.print(f"  • {project['key']}: {project['name']}")
            return 0

        # Analyze single issue
        if args.issue:
            resolution = agent.analyze_issue(args.issue)
            return 0 if resolution else 1

        # Build knowledge graph
        if not args.jql and not args.project:
            console.print(
                "[yellow]Warning:[/yellow] No project or JQL specified. "
                "Using default: fetching all resolved issues with comments."
            )

        kg = agent.run(
            jql=args.jql,
            project_key=args.project,
            max_issues=args.max_issues,
            output_format=args.output_format,
        )

        if kg.nodes:
            console.print(
                f"\n[green]Successfully generated knowledge graph with "
                f"{len(kg.nodes)} nodes and {len(kg.edges)} edges[/green]"
            )
            return 0
        else:
            console.print("[red]No knowledge graph generated[/red]")
            return 1

    except FileNotFoundError as e:
        console.print(
            f"[red]Error:[/red] Configuration file not found. "
            f"Please create .env file with JIRA credentials."
        )
        console.print(f"See .env.example for template.")
        return 1
    except Exception as e:
        console.print(f"[red]Error:[/red] {str(e)}")
        import traceback
        if "--debug" in sys.argv:
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
