"""CrewAI-compatible tools backed by real GitHub REST API calls."""
from typing import Any
from github_client import GitHubClient

def summarize_readme(content: str, limit: int = 1400) -> str:
    if not content.strip():
        return "README is empty."
    cleaned = content.strip()
    return cleaned[:limit].rstrip() + ("\n\n[Summary excerpt truncated.]" if len(cleaned) > limit else "")

try:
    from crewai.tools import BaseTool
    from pydantic import Field

    class RepositoryInfoTool(BaseTool):
        name: str = "repository_info"
        description: str = "Fetch repository metadata including description, stars, forks, issues and owner. Inputs: owner and repo."
        client: Any = Field(default_factory=GitHubClient, exclude=True)
        def _run(self, owner: str, repo: str) -> dict:
            data = self.client.repository(owner, repo)
            return {key: data.get(key) for key in (
                "name", "full_name", "description", "stargazers_count", "forks_count",
                "open_issues_count", "html_url", "visibility", "owner"
            )}

    class LanguageAnalyzerTool(BaseTool):
        name: str = "language_analyzer"
        description: str = "Retrieve programming languages and their byte counts from GitHub. Inputs: owner and repo."
        client: Any = Field(default_factory=GitHubClient, exclude=True)
        def _run(self, owner: str, repo: str) -> dict:
            return self.client.languages(owner, repo)

    class ReadmeReaderTool(BaseTool):
        name: str = "readme_reader"
        description: str = "Fetch and decode a repository README. Inputs: owner and repo."
        client: Any = Field(default_factory=GitHubClient, exclude=True)
        def _run(self, owner: str, repo: str) -> dict:
            result = self.client.readme(owner, repo)
            return {**result, "summary": summarize_readme(result["content"])}
except ImportError:
    # Non-agent GitHub inspection remains available without CrewAI installed.
    class RepositoryInfoTool:
        def __init__(self, client=None): self.client = client or GitHubClient()
        def _run(self, owner, repo):
            data = self.client.repository(owner, repo)
            return {key: data.get(key) for key in ("name", "full_name", "description", "stargazers_count", "forks_count", "open_issues_count", "html_url", "visibility", "owner")}
    class LanguageAnalyzerTool:
        def __init__(self, client=None): self.client = client or GitHubClient()
        def _run(self, owner, repo): return self.client.languages(owner, repo)
    class ReadmeReaderTool:
        def __init__(self, client=None): self.client = client or GitHubClient()
        def _run(self, owner, repo):
            result = self.client.readme(owner, repo)
            return {**result, "summary": summarize_readme(result["content"])}
