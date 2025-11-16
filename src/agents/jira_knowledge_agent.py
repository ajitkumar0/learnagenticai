"""Main JIRA Knowledge Graph Agent orchestrator."""

import logging
from pathlib import Path
from typing import Optional, List
from datetime import datetime

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.table import Table

from ..config.settings import Settings, get_settings
from ..integrations.jira_client import JiraClient
from ..tools.resolution_extractor import ResolutionExtractor
from ..tools.graph_builder import GraphBuilder
from ..models.schemas import KnowledgeGraph, Resolution

logger = logging.getLogger(__name__)
console = Console()


class JiraKnowledgeAgent:
    """Agent that builds knowledge graphs from JIRA issue resolutions."""

    def __init__(self, settings: Optional[Settings] = None):
        """Initialize the agent.

        Args:
            settings: Optional settings, will use default if not provided
        """
        self.settings = settings or get_settings()
        self.jira_client = JiraClient(self.settings)
        self.extractor = ResolutionExtractor(self.settings)
        self.graph_builder = GraphBuilder()

        # Setup logging
        logging.basicConfig(
            level=getattr(logging, self.settings.log_level),
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        )

    def run(
        self,
        jql: Optional[str] = None,
        project_key: Optional[str] = None,
        max_issues: Optional[int] = None,
        output_format: str = "html",
    ) -> KnowledgeGraph:
        """Run the agent to build knowledge graph from JIRA issues.

        Args:
            jql: Custom JQL query (optional)
            project_key: Project key to filter by (optional)
            max_issues: Maximum number of issues to process
            output_format: Output format for visualization (html, png, graphml)

        Returns:
            KnowledgeGraph object
        """
        console.print("\n[bold cyan]JIRA Knowledge Graph Agent[/bold cyan]")
        console.print("=" * 60)

        # Step 1: Fetch issues
        console.print("\n[yellow]Step 1:[/yellow] Fetching JIRA issues...")
        if jql:
            issues = self.jira_client.get_issues(jql=jql, max_results=max_issues)
        else:
            issues = self.jira_client.search_resolved_issues(
                project_key=project_key, max_results=max_issues
            )

        if not issues:
            console.print("[red]No issues found![/red]")
            return KnowledgeGraph()

        console.print(f"[green]✓[/green] Found {len(issues)} issues")

        # Display issues summary
        self._display_issues_summary(issues)

        # Step 2: Extract resolutions
        console.print("\n[yellow]Step 2:[/yellow] Extracting resolutions using AI...")

        resolutions = []
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            console=console,
        ) as progress:
            task = progress.add_task("Processing issues...", total=len(issues))

            for issue in issues:
                resolution = self.extractor.extract(issue)
                if resolution and resolution.confidence_score >= 0.3:
                    resolutions.append(resolution)
                progress.update(task, advance=1)

        console.print(
            f"[green]✓[/green] Extracted {len(resolutions)} resolutions "
            f"(filtered {len(issues) - len(resolutions)} low-confidence)"
        )

        if not resolutions:
            console.print("[red]No valid resolutions extracted![/red]")
            return KnowledgeGraph()

        # Display resolutions summary
        self._display_resolutions_summary(resolutions)

        # Step 3: Build knowledge graph
        console.print("\n[yellow]Step 3:[/yellow] Building knowledge graph...")
        kg = self.graph_builder.build_from_resolutions(resolutions)
        console.print(
            f"[green]✓[/green] Built graph with {len(kg.nodes)} nodes and {len(kg.edges)} edges"
        )

        # Step 4: Save visualization
        console.print(f"\n[yellow]Step 4:[/yellow] Saving visualization...")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_filename = f"knowledge_graph_{timestamp}.{output_format}"
        output_path = self.settings.knowledge_graph_output_dir / output_filename

        self.graph_builder.save_visualization(
            output_path=output_path, format=output_format
        )
        console.print(f"[green]✓[/green] Saved visualization to: {output_path}")

        # Also save GraphML for analysis
        graphml_path = self.settings.knowledge_graph_output_dir / f"knowledge_graph_{timestamp}.graphml"
        self.graph_builder.save_visualization(output_path=graphml_path, format="graphml")
        console.print(f"[green]✓[/green] Saved GraphML to: {graphml_path}")

        console.print("\n[bold green]✓ Knowledge graph generation complete![/bold green]")
        console.print("=" * 60)

        return kg

    def _display_issues_summary(self, issues: List) -> None:
        """Display summary table of fetched issues.

        Args:
            issues: List of JiraIssue objects
        """
        table = Table(title="Fetched Issues Summary")
        table.add_column("Issue Key", style="cyan")
        table.add_column("Type", style="magenta")
        table.add_column("Status", style="green")
        table.add_column("Summary", style="white", max_width=50)

        for issue in issues[:10]:  # Show first 10
            table.add_row(
                issue.key,
                issue.issue_type,
                issue.status,
                issue.summary[:50] + "..." if len(issue.summary) > 50 else issue.summary,
            )

        if len(issues) > 10:
            table.add_row("...", "...", "...", f"and {len(issues) - 10} more")

        console.print(table)

    def _display_resolutions_summary(self, resolutions: List[Resolution]) -> None:
        """Display summary table of extracted resolutions.

        Args:
            resolutions: List of Resolution objects
        """
        table = Table(title="Extracted Resolutions Summary")
        table.add_column("Issue Key", style="cyan")
        table.add_column("Type", style="magenta")
        table.add_column("Confidence", style="green")
        table.add_column("Technologies", style="yellow")

        for res in resolutions[:10]:  # Show first 10
            techs = ", ".join(res.technologies[:3])
            if len(res.technologies) > 3:
                techs += f" +{len(res.technologies) - 3}"

            table.add_row(
                res.issue_key,
                res.resolution_type.value,
                f"{res.confidence_score:.2f}",
                techs if techs else "-",
            )

        if len(resolutions) > 10:
            table.add_row("...", "...", "...", f"and {len(resolutions) - 10} more")

        console.print(table)

    def get_available_projects(self) -> List[dict]:
        """Get list of available JIRA projects.

        Returns:
            List of project dictionaries
        """
        return self.jira_client.get_projects()

    def analyze_issue(self, issue_key: str) -> Optional[Resolution]:
        """Analyze a single JIRA issue and extract its resolution.

        Args:
            issue_key: JIRA issue key (e.g., 'PROJ-123')

        Returns:
            Resolution object or None
        """
        console.print(f"\n[cyan]Analyzing issue: {issue_key}[/cyan]")

        issue = self.jira_client.get_issue_by_key(issue_key)
        if not issue:
            console.print(f"[red]Issue {issue_key} not found![/red]")
            return None

        resolution = self.extractor.extract(issue)
        if resolution:
            console.print(
                f"[green]✓[/green] Extracted resolution with confidence {resolution.confidence_score:.2f}"
            )
            self._display_resolution_details(resolution)
        else:
            console.print("[red]Failed to extract resolution[/red]")

        return resolution

    def _display_resolution_details(self, resolution: Resolution) -> None:
        """Display detailed resolution information.

        Args:
            resolution: Resolution object
        """
        console.print(f"\n[bold]Resolution Details for {resolution.issue_key}[/bold]")
        console.print(f"Type: [magenta]{resolution.resolution_type.value}[/magenta]")
        console.print(f"Confidence: [green]{resolution.confidence_score:.2f}[/green]")
        console.print(f"\nDescription: {resolution.resolution_description}")

        if resolution.root_cause:
            console.print(f"\n[yellow]Root Cause:[/yellow] {resolution.root_cause}")

        if resolution.solution_steps:
            console.print("\n[yellow]Solution Steps:[/yellow]")
            for i, step in enumerate(resolution.solution_steps, 1):
                console.print(f"  {i}. {step}")

        if resolution.technologies:
            console.print(f"\n[yellow]Technologies:[/yellow] {', '.join(resolution.technologies)}")

        if resolution.related_components:
            console.print(
                f"\n[yellow]Components:[/yellow] {', '.join(resolution.related_components)}"
            )

        if resolution.related_issues:
            console.print(
                f"\n[yellow]Related Issues:[/yellow] {', '.join(resolution.related_issues)}"
            )
