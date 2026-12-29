"""Small, unauthenticated GitHub REST API client for public repositories."""
import base64
import re
from typing import Any
import requests

API_ROOT = "https://api.github.com"

class GitHubAPIError(RuntimeError):
    """Raised when GitHub returns an unsuccessful response."""

def parse_repo_url(url: str) -> tuple[str, str]:
    value = (url or "").strip().rstrip("/")
    match = re.match(r"^(?:https?://)?(?:www\.)?github\.com/([^/]+)/([^/#?]+)", value, re.I)
    if not match:
        raise ValueError("Enter a valid GitHub URL in the form https://github.com/owner/repository.")
    owner, repo = match.group(1), match.group(2)
    if repo.endswith(".git"):
        repo = repo[:-4]
    if not owner or not repo:
        raise ValueError("Both repository owner and repository name are required.")
    return owner, repo

class GitHubClient:
    def __init__(self, timeout: int = 20):
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "RepoPilot-AI"
        })

    def _get(self, endpoint: str) -> dict[str, Any]:
        url = f"{API_ROOT}{endpoint}"
        try:
            response = self.session.get(url, timeout=self.timeout)
        except requests.RequestException as exc:
            raise GitHubAPIError(f"Could not connect to GitHub: {exc}") from exc
        if response.status_code == 404:
            raise GitHubAPIError("Repository not found, or it is not public.")
        if response.status_code == 403:
            remaining = response.headers.get("X-RateLimit-Remaining", "unknown")
            raise GitHubAPIError(f"GitHub API access limited or forbidden (remaining: {remaining}). Try again later.")
        if not response.ok:
            raise GitHubAPIError(f"GitHub API returned HTTP {response.status_code}: {response.text[:250]}")
        try:
            return response.json()
        except ValueError as exc:
            raise GitHubAPIError("GitHub returned an invalid JSON response.") from exc

    def repository(self, owner: str, repo: str) -> dict[str, Any]:
        return self._get(f"/repos/{owner}/{repo}")

    def languages(self, owner: str, repo: str) -> dict[str, int]:
        return self._get(f"/repos/{owner}/{repo}/languages")

    def readme(self, owner: str, repo: str) -> dict[str, str]:
        data = self._get(f"/repos/{owner}/{repo}/readme")
        try:
            content = base64.b64decode(data.get("content", "")).decode("utf-8", errors="replace")
        except (ValueError, TypeError) as exc:
            raise GitHubAPIError("Could not decode repository README.") from exc
        return {"name": data.get("name", "README"), "html_url": data.get("html_url", ""), "content": content}
