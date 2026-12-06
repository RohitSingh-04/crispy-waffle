from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests

from ProjectHandler.add_project import list_projects
from ProjectHandler.models import Project

GITHUB_API_BASE = "https://api.github.com"


class GitHubImportError(RuntimeError):
    """Raised when fetching repositories from GitHub fails."""


@dataclass
class GitHubRepoCandidate:
    """Draft Project paired with GitHub metadata for user review before import."""

    project: Project
    language: str = ""
    stars: int = 0
    is_fork: bool = False
    updated_at: str = ""
    already_exists: bool = False
    keep: bool = False


def parse_github_target(target: str) -> tuple[str, str | None]:
    """Parse a GitHub username, profile URL, or repository URL into (owner, repo_or_none)."""
    cleaned = target.strip().rstrip("/")
    if not cleaned:
        raise ValueError("Please enter a GitHub username or repository URL.")

    if "://" in cleaned or cleaned.startswith("github.com"):
        if not cleaned.startswith("http"):
            cleaned = f"https://{cleaned}"
        parsed = urlparse(cleaned)
        if "github.com" not in parsed.netloc.lower():
            raise ValueError("URL must point to github.com.")
        parts = [p for p in parsed.path.split("/") if p]
        if not parts:
            raise ValueError("GitHub URL does not include a username.")
        owner = parts[0]
        repo = parts[1].removesuffix(".git") if len(parts) >= 2 else None
        return owner, repo

    if "/" in cleaned:
        parts = [p for p in cleaned.split("/") if p]
        if len(parts) == 2:
            return parts[0], parts[1].removesuffix(".git")

    return cleaned, None


def _build_headers(token: str | None = None) -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "PortfolioProjectManager/1.0",
    }
    if token and token.strip():
        headers["Authorization"] = f"Bearer {token.strip()}"
    return headers


def normalize_git_url(url: str) -> str:
    """Normalize a Git repository URL for duplicate comparison."""
    cleaned = url.strip().rstrip("/").lower()
    if cleaned.endswith(".git"):
        cleaned = cleaned[:-4]
    return cleaned


def normalize_project_key(name: str) -> str:
    """Normalize a project name (ignoring separators/case) for duplicate detection."""
    return re.sub(r"[^a-z0-9]", "", name.strip().lower())


def build_existing_lookup(
    existing_projects: list[Project],
) -> tuple[set[str], set[str]]:
    """Build normalized URL and name sets from existing projects."""
    existing_urls = {
        normalize_git_url(p.git_url) for p in existing_projects if p.git_url.strip()
    }
    existing_keys = {
        normalize_project_key(p.project_name)
        for p in existing_projects
        if p.project_name.strip()
    }
    return existing_urls, existing_keys


def is_existing_project(
    name: str,
    git_url: str,
    existing_urls: set[str],
    existing_keys: set[str],
) -> bool:
    """Return True if a repo matches an existing project by Git URL or normalized name."""
    norm_url = normalize_git_url(git_url)
    norm_key = normalize_project_key(name)
    return (bool(norm_url) and norm_url in existing_urls) or (
        bool(norm_key) and norm_key in existing_keys
    )


def _repo_to_candidate(
    repo: dict[str, Any],
    existing_urls: set[str],
    existing_keys: set[str],
) -> GitHubRepoCandidate:
    name = str(repo.get("name") or "").strip()
    desc = str(repo.get("description") or "").strip()
    html_url = str(repo.get("html_url") or "").strip()
    homepage = str(repo.get("homepage") or "").strip()
    if homepage and not homepage.startswith(("http://", "https://")):
        homepage = f"https://{homepage}"

    already_exists = is_existing_project(name, html_url, existing_urls, existing_keys)

    project = Project(
        id=0,
        project_name=name,
        desc=desc,
        on_git=bool(html_url),
        is_deployed=bool(homepage),
        git_url=html_url,
        deployement_url=homepage,
        icon_url="",
    )

    return GitHubRepoCandidate(
        project=project,
        language=str(repo.get("language") or ""),
        stars=int(repo.get("stargazers_count") or 0),
        is_fork=bool(repo.get("fork", False)),
        updated_at=str(repo.get("updated_at") or "")[:10],
        already_exists=already_exists,
        keep=False,
    )


def fetch_github_candidates(
    target: str,
    token: str | None = None,
    include_forks: bool = True,
    json_path: str | Path | None = None,
    timeout: float = 15.0,
) -> list[GitHubRepoCandidate]:
    """Fetch GitHub repositories and return editable candidates for review."""
    owner, repo_name = parse_github_target(target)
    headers = _build_headers(token)

    try:
        if repo_name:
            url = f"{GITHUB_API_BASE}/repos/{owner}/{repo_name}"
            response = requests.get(url, headers=headers, timeout=timeout)
        else:
            url = f"{GITHUB_API_BASE}/users/{owner}/repos"
            response = requests.get(
                url,
                headers=headers,
                params={"sort": "updated", "direction": "desc", "per_page": 100},
                timeout=timeout,
            )
    except requests.RequestException as exc:
        raise GitHubImportError(f"Network error contacting GitHub: {exc}") from exc

    if response.status_code == 404:
        raise GitHubImportError(f"GitHub target '{target}' was not found (404).")
    if response.status_code == 403:
        raise GitHubImportError(
            "GitHub API rate limit exceeded or access forbidden (403). "
            "Add a personal access token if needed."
        )
    if response.status_code == 401:
        raise GitHubImportError("Invalid GitHub token (401 Unauthorized).")
    if not response.ok:
        raise GitHubImportError(
            f"GitHub API error ({response.status_code}): {response.text[:200]}"
        )

    payload = response.json()
    repos = [payload] if isinstance(payload, dict) else list(payload)

    existing = list_projects(json_path)
    existing_urls, existing_keys = build_existing_lookup(existing)

    candidates: list[GitHubRepoCandidate] = []
    for repo in repos:
        if not include_forks and repo.get("fork"):
            continue
        candidates.append(_repo_to_candidate(repo, existing_urls, existing_keys))

    return candidates
