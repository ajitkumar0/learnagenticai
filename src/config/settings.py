"""Application settings and configuration."""

from functools import lru_cache
from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # JIRA Configuration
    jira_server: str = Field(..., description="JIRA server URL")
    jira_email: Optional[str] = Field(None, description="JIRA email for cloud instances")
    jira_api_token: Optional[str] = Field(None, description="JIRA API token for cloud")
    jira_username: Optional[str] = Field(None, description="JIRA username for datacenter")
    jira_password: Optional[str] = Field(None, description="JIRA password for datacenter")

    # Anthropic API
    anthropic_api_key: str = Field(..., description="Anthropic API key")

    # Agent Configuration
    max_issues_per_batch: int = Field(50, description="Maximum issues to process per batch")
    knowledge_graph_output_dir: Path = Field(
        Path("./output/graphs"), description="Directory for knowledge graph outputs"
    )
    log_level: str = Field("INFO", description="Logging level")

    # LLM Configuration
    model_name: str = Field("claude-sonnet-4-5-20250929", description="Claude model to use")
    temperature: float = Field(0.1, description="LLM temperature for extraction")
    max_tokens: int = Field(4096, description="Maximum tokens for LLM responses")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Ensure output directory exists
        self.knowledge_graph_output_dir.mkdir(parents=True, exist_ok=True)

    @property
    def is_jira_cloud(self) -> bool:
        """Check if using JIRA Cloud (vs Datacenter)."""
        return self.jira_email is not None and self.jira_api_token is not None

    @property
    def is_jira_datacenter(self) -> bool:
        """Check if using JIRA Datacenter."""
        return self.jira_username is not None and self.jira_password is not None


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
