"""JIRA API client for fetching issues and comments."""

import logging
from datetime import datetime
from typing import List, Optional, Dict, Any

from jira import JIRA
from jira.exceptions import JIRAError
from tenacity import retry, stop_after_attempt, wait_exponential

from ..config.settings import Settings
from ..models.schemas import JiraIssue, JiraComment

logger = logging.getLogger(__name__)


class JiraClient:
    """Client for interacting with JIRA API."""

    def __init__(self, settings: Settings):
        """Initialize JIRA client with credentials.

        Args:
            settings: Application settings containing JIRA credentials
        """
        self.settings = settings
        self.client = self._create_client()

    def _create_client(self) -> JIRA:
        """Create JIRA client instance based on configuration."""
        try:
            if self.settings.is_jira_cloud:
                # JIRA Cloud uses email + API token
                logger.info(f"Connecting to JIRA Cloud: {self.settings.jira_server}")
                return JIRA(
                    server=self.settings.jira_server,
                    basic_auth=(self.settings.jira_email, self.settings.jira_api_token),
                )
            elif self.settings.is_jira_datacenter:
                # JIRA Datacenter uses username + password
                logger.info(f"Connecting to JIRA Datacenter: {self.settings.jira_server}")
                return JIRA(
                    server=self.settings.jira_server,
                    basic_auth=(self.settings.jira_username, self.settings.jira_password),
                )
            else:
                raise ValueError(
                    "Invalid JIRA credentials. Provide either "
                    "(jira_email + jira_api_token) or (jira_username + jira_password)"
                )
        except JIRAError as e:
            logger.error(f"Failed to connect to JIRA: {e}")
            raise

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
    def get_issues(
        self,
        jql: str,
        max_results: Optional[int] = None,
        fields: Optional[List[str]] = None,
    ) -> List[JiraIssue]:
        """Fetch issues using JQL query.

        Args:
            jql: JQL query string
            max_results: Maximum number of results to return
            fields: List of fields to retrieve

        Returns:
            List of JiraIssue objects
        """
        max_results = max_results or self.settings.max_issues_per_batch

        # Default fields to retrieve
        if fields is None:
            fields = [
                "key",
                "summary",
                "description",
                "issuetype",
                "status",
                "priority",
                "assignee",
                "reporter",
                "created",
                "updated",
                "labels",
                "components",
                "resolution",
                "resolutiondate",
                "comment",
            ]

        try:
            logger.info(f"Fetching issues with JQL: {jql}")
            raw_issues = self.client.search_issues(
                jql_str=jql,
                maxResults=max_results,
                fields=",".join(fields),
            )

            issues = []
            for raw_issue in raw_issues:
                issue = self._parse_issue(raw_issue)
                issues.append(issue)

            logger.info(f"Successfully fetched {len(issues)} issues")
            return issues

        except JIRAError as e:
            logger.error(f"Failed to fetch issues: {e}")
            raise

    def get_issue_by_key(self, issue_key: str) -> Optional[JiraIssue]:
        """Fetch a single issue by key.

        Args:
            issue_key: JIRA issue key (e.g., 'PROJ-123')

        Returns:
            JiraIssue object or None if not found
        """
        try:
            logger.info(f"Fetching issue: {issue_key}")
            raw_issue = self.client.issue(issue_key)
            return self._parse_issue(raw_issue)
        except JIRAError as e:
            logger.error(f"Failed to fetch issue {issue_key}: {e}")
            return None

    def _parse_issue(self, raw_issue: Any) -> JiraIssue:
        """Parse raw JIRA issue into JiraIssue model.

        Args:
            raw_issue: Raw issue object from JIRA API

        Returns:
            Parsed JiraIssue object
        """
        fields = raw_issue.fields

        # Parse comments
        comments = []
        if hasattr(fields, "comment") and fields.comment:
            for comment in fields.comment.comments:
                comments.append(
                    JiraComment(
                        id=comment.id,
                        author=comment.author.displayName if hasattr(comment.author, "displayName") else str(comment.author),
                        body=comment.body,
                        created=datetime.fromisoformat(comment.created.replace("Z", "+00:00")),
                        updated=datetime.fromisoformat(comment.updated.replace("Z", "+00:00"))
                        if hasattr(comment, "updated")
                        else None,
                    )
                )

        # Parse components
        components = [comp.name for comp in fields.components] if fields.components else []

        # Parse dates
        created = datetime.fromisoformat(fields.created.replace("Z", "+00:00"))
        updated = datetime.fromisoformat(fields.updated.replace("Z", "+00:00"))
        resolution_date = None
        if fields.resolutiondate:
            resolution_date = datetime.fromisoformat(
                fields.resolutiondate.replace("Z", "+00:00")
            )

        return JiraIssue(
            key=raw_issue.key,
            summary=fields.summary,
            description=fields.description if hasattr(fields, "description") else None,
            issue_type=fields.issuetype.name,
            status=fields.status.name,
            priority=fields.priority.name if hasattr(fields, "priority") and fields.priority else None,
            assignee=fields.assignee.displayName if hasattr(fields, "assignee") and fields.assignee else None,
            reporter=fields.reporter.displayName if hasattr(fields, "reporter") and fields.reporter else None,
            created=created,
            updated=updated,
            labels=list(fields.labels) if fields.labels else [],
            components=components,
            comments=comments,
            resolution=fields.resolution.name if hasattr(fields, "resolution") and fields.resolution else None,
            resolution_date=resolution_date,
        )

    def search_resolved_issues(
        self,
        project_key: Optional[str] = None,
        max_results: Optional[int] = None,
    ) -> List[JiraIssue]:
        """Search for resolved issues with comments.

        Args:
            project_key: Optional project key to filter by
            max_results: Maximum number of results

        Returns:
            List of resolved JiraIssue objects
        """
        # Build JQL query for resolved issues with comments
        jql_parts = ["resolution is not EMPTY", "comment is not EMPTY"]

        if project_key:
            jql_parts.insert(0, f"project = {project_key}")

        jql = " AND ".join(jql_parts)
        jql += " ORDER BY updated DESC"

        return self.get_issues(jql=jql, max_results=max_results)

    def get_projects(self) -> List[Dict[str, str]]:
        """Get list of available projects.

        Returns:
            List of project dictionaries with key and name
        """
        try:
            projects = self.client.projects()
            return [{"key": p.key, "name": p.name} for p in projects]
        except JIRAError as e:
            logger.error(f"Failed to fetch projects: {e}")
            return []
