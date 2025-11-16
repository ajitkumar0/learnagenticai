"""Pydantic models for data structures."""

from datetime import datetime
from typing import List, Optional, Dict, Any
from enum import Enum

from pydantic import BaseModel, Field


class JiraComment(BaseModel):
    """JIRA issue comment model."""

    id: str
    author: str
    body: str
    created: datetime
    updated: Optional[datetime] = None


class JiraIssue(BaseModel):
    """JIRA issue model."""

    key: str
    summary: str
    description: Optional[str] = None
    issue_type: str
    status: str
    priority: Optional[str] = None
    assignee: Optional[str] = None
    reporter: Optional[str] = None
    created: datetime
    updated: datetime
    labels: List[str] = Field(default_factory=list)
    components: List[str] = Field(default_factory=list)
    comments: List[JiraComment] = Field(default_factory=list)
    resolution: Optional[str] = None
    resolution_date: Optional[datetime] = None


class ResolutionType(str, Enum):
    """Types of resolutions that can be extracted."""

    BUG_FIX = "bug_fix"
    CONFIGURATION_CHANGE = "configuration_change"
    CODE_CHANGE = "code_change"
    WORKAROUND = "workaround"
    DOCUMENTATION = "documentation"
    THIRD_PARTY = "third_party"
    WONT_FIX = "wont_fix"
    DUPLICATE = "duplicate"
    OTHER = "other"


class Resolution(BaseModel):
    """Extracted resolution from issue comments."""

    issue_key: str
    summary: str
    resolution_type: ResolutionType
    resolution_description: str
    root_cause: Optional[str] = None
    solution_steps: List[str] = Field(default_factory=list)
    related_components: List[str] = Field(default_factory=list)
    related_issues: List[str] = Field(default_factory=list)
    technologies: List[str] = Field(default_factory=list)
    keywords: List[str] = Field(default_factory=list)
    confidence_score: float = Field(ge=0.0, le=1.0, default=0.5)


class NodeType(str, Enum):
    """Types of nodes in the knowledge graph."""

    ISSUE = "issue"
    COMPONENT = "component"
    TECHNOLOGY = "technology"
    ROOT_CAUSE = "root_cause"
    SOLUTION = "solution"
    KEYWORD = "keyword"


class KnowledgeNode(BaseModel):
    """Node in the knowledge graph."""

    id: str
    label: str
    node_type: NodeType
    properties: Dict[str, Any] = Field(default_factory=dict)


class EdgeType(str, Enum):
    """Types of edges in the knowledge graph."""

    AFFECTS = "affects"
    RELATES_TO = "relates_to"
    SOLVED_BY = "solved_by"
    CAUSED_BY = "caused_by"
    USES = "uses"
    SIMILAR_TO = "similar_to"
    DUPLICATE_OF = "duplicate_of"


class KnowledgeEdge(BaseModel):
    """Edge in the knowledge graph."""

    source: str
    target: str
    edge_type: EdgeType
    weight: float = Field(ge=0.0, le=1.0, default=1.0)
    properties: Dict[str, Any] = Field(default_factory=dict)


class KnowledgeGraph(BaseModel):
    """Complete knowledge graph structure."""

    nodes: List[KnowledgeNode] = Field(default_factory=list)
    edges: List[KnowledgeEdge] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    def add_node(self, node: KnowledgeNode) -> None:
        """Add a node to the graph if it doesn't exist."""
        if not any(n.id == node.id for n in self.nodes):
            self.nodes.append(node)

    def add_edge(self, edge: KnowledgeEdge) -> None:
        """Add an edge to the graph."""
        self.edges.append(edge)

    def get_node(self, node_id: str) -> Optional[KnowledgeNode]:
        """Get a node by ID."""
        return next((n for n in self.nodes if n.id == node_id), None)
