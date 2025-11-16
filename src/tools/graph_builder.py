"""Knowledge graph builder from resolutions."""

import logging
from pathlib import Path
from typing import List, Dict, Set
from datetime import datetime

import networkx as nx
import matplotlib.pyplot as plt
from pyvis.network import Network

from ..models.schemas import (
    Resolution,
    KnowledgeGraph,
    KnowledgeNode,
    KnowledgeEdge,
    NodeType,
    EdgeType,
)

logger = logging.getLogger(__name__)


class GraphBuilder:
    """Build knowledge graphs from issue resolutions."""

    def __init__(self):
        """Initialize the graph builder."""
        self.kg = KnowledgeGraph()

    def build_from_resolutions(self, resolutions: List[Resolution]) -> KnowledgeGraph:
        """Build knowledge graph from list of resolutions.

        Args:
            resolutions: List of Resolution objects

        Returns:
            KnowledgeGraph object
        """
        logger.info(f"Building knowledge graph from {len(resolutions)} resolutions")

        # Reset graph
        self.kg = KnowledgeGraph(
            metadata={
                "created_at": datetime.now().isoformat(),
                "num_resolutions": len(resolutions),
            }
        )

        # Process each resolution
        for resolution in resolutions:
            self._add_resolution_to_graph(resolution)

        # Add similarity edges
        self._add_similarity_edges(resolutions)

        logger.info(
            f"Built graph with {len(self.kg.nodes)} nodes and {len(self.kg.edges)} edges"
        )
        return self.kg

    def _add_resolution_to_graph(self, resolution: Resolution) -> None:
        """Add a resolution and its entities to the graph.

        Args:
            resolution: Resolution object
        """
        # Add issue node
        issue_node = KnowledgeNode(
            id=resolution.issue_key,
            label=resolution.summary,
            node_type=NodeType.ISSUE,
            properties={
                "resolution_type": resolution.resolution_type.value,
                "confidence": resolution.confidence_score,
                "description": resolution.resolution_description,
            },
        )
        self.kg.add_node(issue_node)

        # Add root cause node if exists
        if resolution.root_cause:
            root_cause_id = f"root_cause_{hash(resolution.root_cause) % 10000}"
            root_cause_node = KnowledgeNode(
                id=root_cause_id,
                label=resolution.root_cause[:100],  # Truncate for readability
                node_type=NodeType.ROOT_CAUSE,
                properties={"description": resolution.root_cause},
            )
            self.kg.add_node(root_cause_node)

            # Connect issue to root cause
            self.kg.add_edge(
                KnowledgeEdge(
                    source=resolution.issue_key,
                    target=root_cause_id,
                    edge_type=EdgeType.CAUSED_BY,
                    weight=resolution.confidence_score,
                )
            )

        # Add solution nodes
        for i, step in enumerate(resolution.solution_steps):
            solution_id = f"solution_{resolution.issue_key}_{i}"
            solution_node = KnowledgeNode(
                id=solution_id,
                label=step[:100],
                node_type=NodeType.SOLUTION,
                properties={"description": step, "step_number": i + 1},
            )
            self.kg.add_node(solution_node)

            # Connect issue to solution
            self.kg.add_edge(
                KnowledgeEdge(
                    source=resolution.issue_key,
                    target=solution_id,
                    edge_type=EdgeType.SOLVED_BY,
                    weight=resolution.confidence_score,
                )
            )

        # Add component nodes
        for component in resolution.related_components:
            component_id = f"component_{component.lower().replace(' ', '_')}"
            component_node = KnowledgeNode(
                id=component_id,
                label=component,
                node_type=NodeType.COMPONENT,
                properties={"name": component},
            )
            self.kg.add_node(component_node)

            # Connect issue to component
            self.kg.add_edge(
                KnowledgeEdge(
                    source=resolution.issue_key,
                    target=component_id,
                    edge_type=EdgeType.AFFECTS,
                    weight=0.8,
                )
            )

        # Add technology nodes
        for tech in resolution.technologies:
            tech_id = f"tech_{tech.lower().replace(' ', '_')}"
            tech_node = KnowledgeNode(
                id=tech_id,
                label=tech,
                node_type=NodeType.TECHNOLOGY,
                properties={"name": tech},
            )
            self.kg.add_node(tech_node)

            # Connect issue to technology
            self.kg.add_edge(
                KnowledgeEdge(
                    source=resolution.issue_key,
                    target=tech_id,
                    edge_type=EdgeType.USES,
                    weight=0.7,
                )
            )

        # Add keyword nodes
        for keyword in resolution.keywords:
            keyword_id = f"keyword_{keyword.lower().replace(' ', '_')}"
            keyword_node = KnowledgeNode(
                id=keyword_id,
                label=keyword,
                node_type=NodeType.KEYWORD,
                properties={"name": keyword},
            )
            self.kg.add_node(keyword_node)

            # Connect issue to keyword
            self.kg.add_edge(
                KnowledgeEdge(
                    source=resolution.issue_key,
                    target=keyword_id,
                    edge_type=EdgeType.RELATES_TO,
                    weight=0.5,
                )
            )

        # Add related issue edges
        for related_issue in resolution.related_issues:
            # Check if this is marked as duplicate
            if "duplicate" in resolution.resolution_type.value.lower():
                edge_type = EdgeType.DUPLICATE_OF
            else:
                edge_type = EdgeType.RELATES_TO

            self.kg.add_edge(
                KnowledgeEdge(
                    source=resolution.issue_key,
                    target=related_issue,
                    edge_type=edge_type,
                    weight=0.9,
                )
            )

    def _add_similarity_edges(self, resolutions: List[Resolution]) -> None:
        """Add similarity edges between issues with shared entities.

        Args:
            resolutions: List of resolutions
        """
        # Group issues by shared components and technologies
        for i, res1 in enumerate(resolutions):
            for res2 in resolutions[i + 1 :]:
                similarity_score = self._calculate_similarity(res1, res2)

                if similarity_score > 0.3:  # Threshold for similarity
                    self.kg.add_edge(
                        KnowledgeEdge(
                            source=res1.issue_key,
                            target=res2.issue_key,
                            edge_type=EdgeType.SIMILAR_TO,
                            weight=similarity_score,
                        )
                    )

    def _calculate_similarity(self, res1: Resolution, res2: Resolution) -> float:
        """Calculate similarity score between two resolutions.

        Args:
            res1: First resolution
            res2: Second resolution

        Returns:
            Similarity score between 0 and 1
        """
        # Compare components, technologies, and keywords
        components1 = set(res1.related_components)
        components2 = set(res2.related_components)

        tech1 = set(res1.technologies)
        tech2 = set(res2.technologies)

        keywords1 = set(res1.keywords)
        keywords2 = set(res2.keywords)

        # Jaccard similarity
        def jaccard(s1: Set, s2: Set) -> float:
            if not s1 and not s2:
                return 0.0
            union = s1 | s2
            if not union:
                return 0.0
            intersection = s1 & s2
            return len(intersection) / len(union)

        comp_sim = jaccard(components1, components2)
        tech_sim = jaccard(tech1, tech2)
        keyword_sim = jaccard(keywords1, keywords2)

        # Weighted average
        similarity = 0.4 * comp_sim + 0.4 * tech_sim + 0.2 * keyword_sim

        # Bonus if same resolution type
        if res1.resolution_type == res2.resolution_type:
            similarity += 0.1

        return min(similarity, 1.0)

    def export_to_networkx(self) -> nx.DiGraph:
        """Export knowledge graph to NetworkX format.

        Returns:
            NetworkX directed graph
        """
        G = nx.DiGraph()

        # Add nodes
        for node in self.kg.nodes:
            G.add_node(
                node.id,
                label=node.label,
                node_type=node.node_type.value,
                **node.properties,
            )

        # Add edges
        for edge in self.kg.edges:
            G.add_edge(
                edge.source,
                edge.target,
                edge_type=edge.edge_type.value,
                weight=edge.weight,
                **edge.properties,
            )

        return G

    def save_visualization(
        self,
        output_path: Path,
        format: str = "html",
        show_labels: bool = True,
    ) -> None:
        """Save knowledge graph visualization.

        Args:
            output_path: Path to save the visualization
            format: Output format ('html', 'png', 'graphml')
            show_labels: Whether to show node labels
        """
        logger.info(f"Saving visualization to {output_path}")

        if format == "html":
            self._save_interactive_html(output_path, show_labels)
        elif format == "png":
            self._save_static_image(output_path, show_labels)
        elif format == "graphml":
            self._save_graphml(output_path)
        else:
            raise ValueError(f"Unsupported format: {format}")

    def _save_interactive_html(self, output_path: Path, show_labels: bool) -> None:
        """Save interactive HTML visualization using pyvis."""
        net = Network(
            height="800px",
            width="100%",
            directed=True,
            notebook=False,
            bgcolor="#ffffff",
            font_color="#000000",
        )

        # Color scheme by node type
        colors = {
            NodeType.ISSUE: "#FF6B6B",
            NodeType.COMPONENT: "#4ECDC4",
            NodeType.TECHNOLOGY: "#45B7D1",
            NodeType.ROOT_CAUSE: "#FFA07A",
            NodeType.SOLUTION: "#98D8C8",
            NodeType.KEYWORD: "#C7CEEA",
        }

        # Add nodes
        for node in self.kg.nodes:
            color = colors.get(node.node_type, "#CCCCCC")
            title = f"{node.node_type.value}: {node.label}"
            net.add_node(
                node.id,
                label=node.label if show_labels else "",
                title=title,
                color=color,
                size=20,
            )

        # Add edges
        for edge in self.kg.edges:
            net.add_edge(
                edge.source,
                edge.target,
                title=edge.edge_type.value,
                value=edge.weight,
            )

        # Configure physics
        net.set_options(
            """
        {
          "physics": {
            "barnesHut": {
              "gravitationalConstant": -30000,
              "springLength": 200,
              "springConstant": 0.04
            }
          }
        }
        """
        )

        net.save_graph(str(output_path))
        logger.info(f"Saved interactive HTML to {output_path}")

    def _save_static_image(self, output_path: Path, show_labels: bool) -> None:
        """Save static PNG image using matplotlib."""
        G = self.export_to_networkx()

        plt.figure(figsize=(20, 15))
        pos = nx.spring_layout(G, k=2, iterations=50)

        # Color nodes by type
        color_map = []
        for node_id in G.nodes():
            node = self.kg.get_node(node_id)
            if node:
                colors = {
                    NodeType.ISSUE: "red",
                    NodeType.COMPONENT: "lightblue",
                    NodeType.TECHNOLOGY: "lightgreen",
                    NodeType.ROOT_CAUSE: "orange",
                    NodeType.SOLUTION: "green",
                    NodeType.KEYWORD: "purple",
                }
                color_map.append(colors.get(node.node_type, "gray"))
            else:
                color_map.append("gray")

        nx.draw(
            G,
            pos,
            node_color=color_map,
            with_labels=show_labels,
            node_size=500,
            font_size=8,
            arrows=True,
            edge_color="gray",
            alpha=0.7,
        )

        plt.savefig(output_path, dpi=300, bbox_inches="tight")
        plt.close()
        logger.info(f"Saved static image to {output_path}")

    def _save_graphml(self, output_path: Path) -> None:
        """Save graph in GraphML format."""
        G = self.export_to_networkx()
        nx.write_graphml(G, str(output_path))
        logger.info(f"Saved GraphML to {output_path}")
