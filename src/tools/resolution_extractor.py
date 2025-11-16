"""LLM-based resolution extractor from JIRA comments."""

import json
import logging
from typing import Optional

from anthropic import Anthropic

from ..config.settings import Settings
from ..models.schemas import JiraIssue, Resolution, ResolutionType

logger = logging.getLogger(__name__)


class ResolutionExtractor:
    """Extract structured resolution information from JIRA issues using LLM."""

    SYSTEM_PROMPT = """You are an expert at analyzing JIRA tickets and extracting structured resolution information.
Your task is to analyze the issue description and comments to identify how the issue was resolved.

Extract the following information:
1. Resolution type (bug_fix, configuration_change, code_change, workaround, documentation, third_party, wont_fix, duplicate, other)
2. Clear resolution description
3. Root cause if mentioned
4. Solution steps taken
5. Related components/services
6. Related issues mentioned
7. Technologies involved
8. Important keywords
9. Confidence score (0.0-1.0) based on clarity of resolution

Return ONLY a valid JSON object matching this schema:
{
  "resolution_type": "bug_fix|configuration_change|code_change|workaround|documentation|third_party|wont_fix|duplicate|other",
  "resolution_description": "Clear description of how it was resolved",
  "root_cause": "Root cause if identified, or null",
  "solution_steps": ["step 1", "step 2"],
  "related_components": ["component1", "component2"],
  "related_issues": ["PROJ-123", "PROJ-456"],
  "technologies": ["Java", "Redis", "etc"],
  "keywords": ["keyword1", "keyword2"],
  "confidence_score": 0.8
}

If the issue is not resolved or resolution is unclear, set confidence_score below 0.3."""

    def __init__(self, settings: Settings):
        """Initialize the resolution extractor.

        Args:
            settings: Application settings
        """
        self.settings = settings
        self.client = Anthropic(api_key=settings.anthropic_api_key)

    def extract(self, issue: JiraIssue) -> Optional[Resolution]:
        """Extract resolution from a JIRA issue.

        Args:
            issue: JIRA issue to analyze

        Returns:
            Resolution object or None if extraction fails
        """
        logger.info(f"Extracting resolution from {issue.key}")

        # Build context from issue
        context = self._build_context(issue)

        # Call LLM
        try:
            response = self.client.messages.create(
                model=self.settings.model_name,
                max_tokens=self.settings.max_tokens,
                temperature=self.settings.temperature,
                system=self.SYSTEM_PROMPT,
                messages=[{"role": "user", "content": context}],
            )

            # Parse response
            response_text = response.content[0].text.strip()

            # Extract JSON from response (in case LLM adds extra text)
            json_start = response_text.find("{")
            json_end = response_text.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                response_text = response_text[json_start:json_end]

            resolution_data = json.loads(response_text)

            # Create Resolution object
            resolution = Resolution(
                issue_key=issue.key,
                summary=issue.summary,
                resolution_type=ResolutionType(resolution_data["resolution_type"]),
                resolution_description=resolution_data["resolution_description"],
                root_cause=resolution_data.get("root_cause"),
                solution_steps=resolution_data.get("solution_steps", []),
                related_components=resolution_data.get("related_components", []),
                related_issues=resolution_data.get("related_issues", []),
                technologies=resolution_data.get("technologies", []),
                keywords=resolution_data.get("keywords", []),
                confidence_score=resolution_data.get("confidence_score", 0.5),
            )

            logger.info(
                f"Extracted resolution for {issue.key} with confidence {resolution.confidence_score:.2f}"
            )
            return resolution

        except Exception as e:
            logger.error(f"Failed to extract resolution from {issue.key}: {e}")
            return None

    def _build_context(self, issue: JiraIssue) -> str:
        """Build context string from issue for LLM.

        Args:
            issue: JIRA issue

        Returns:
            Formatted context string
        """
        context_parts = [
            f"Issue Key: {issue.key}",
            f"Summary: {issue.summary}",
            f"Issue Type: {issue.issue_type}",
            f"Status: {issue.status}",
        ]

        if issue.priority:
            context_parts.append(f"Priority: {issue.priority}")

        if issue.components:
            context_parts.append(f"Components: {', '.join(issue.components)}")

        if issue.labels:
            context_parts.append(f"Labels: {', '.join(issue.labels)}")

        if issue.description:
            context_parts.append(f"\nDescription:\n{issue.description}")

        if issue.resolution:
            context_parts.append(f"\nResolution Status: {issue.resolution}")

        if issue.comments:
            context_parts.append(f"\n--- Comments ({len(issue.comments)}) ---")
            for i, comment in enumerate(issue.comments, 1):
                context_parts.append(
                    f"\nComment {i} by {comment.author} on {comment.created.strftime('%Y-%m-%d %H:%M')}:"
                )
                context_parts.append(comment.body)

        return "\n".join(context_parts)

    def extract_batch(self, issues: list[JiraIssue]) -> list[Resolution]:
        """Extract resolutions from multiple issues.

        Args:
            issues: List of JIRA issues

        Returns:
            List of Resolution objects
        """
        resolutions = []
        for issue in issues:
            resolution = self.extract(issue)
            if resolution and resolution.confidence_score >= 0.3:
                resolutions.append(resolution)
            else:
                logger.warning(
                    f"Skipping {issue.key} - low confidence or extraction failed"
                )

        logger.info(f"Extracted {len(resolutions)} resolutions from {len(issues)} issues")
        return resolutions
