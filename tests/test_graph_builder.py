"""Tests for GraphBuilder."""

import pytest
from src.tools.graph_builder import GraphBuilder
from src.models.schemas import Resolution, ResolutionType


@pytest.fixture
def sample_resolutions():
    """Create sample resolutions for testing."""
    return [
        Resolution(
            issue_key="TEST-1",
            summary="Database connection timeout",
            resolution_type=ResolutionType.BUG_FIX,
            resolution_description="Increased connection pool size",
            root_cause="Connection pool exhaustion under high load",
            solution_steps=[
                "Increased max connections from 10 to 50",
                "Added connection timeout monitoring",
            ],
            related_components=["Database", "API Server"],
            related_issues=["TEST-2"],
            technologies=["PostgreSQL", "Python"],
            keywords=["timeout", "performance", "database"],
            confidence_score=0.9,
        ),
        Resolution(
            issue_key="TEST-2",
            summary="Slow API response times",
            resolution_type=ResolutionType.CONFIGURATION_CHANGE,
            resolution_description="Optimized database queries",
            root_cause="Missing database indexes",
            solution_steps=["Added indexes on frequently queried columns"],
            related_components=["Database", "API Server"],
            related_issues=["TEST-1"],
            technologies=["PostgreSQL"],
            keywords=["performance", "database", "optimization"],
            confidence_score=0.85,
        ),
    ]


def test_build_graph(sample_resolutions):
    """Test building knowledge graph from resolutions."""
    builder = GraphBuilder()
    kg = builder.build_from_resolutions(sample_resolutions)

    assert len(kg.nodes) > 0
    assert len(kg.edges) > 0

    # Check that issue nodes exist
    issue_nodes = [n for n in kg.nodes if n.node_type.value == "issue"]
    assert len(issue_nodes) == 2


def test_similarity_edges(sample_resolutions):
    """Test that similarity edges are created."""
    builder = GraphBuilder()
    kg = builder.build_from_resolutions(sample_resolutions)

    # Should have similarity edge between TEST-1 and TEST-2
    # (they share components and technologies)
    similarity_edges = [e for e in kg.edges if e.edge_type.value == "similar_to"]
    assert len(similarity_edges) > 0


def test_export_networkx(sample_resolutions):
    """Test exporting to NetworkX format."""
    builder = GraphBuilder()
    builder.build_from_resolutions(sample_resolutions)

    G = builder.export_to_networkx()
    assert G.number_of_nodes() > 0
    assert G.number_of_edges() > 0
