from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse


def validate_url(url: str, field_label: str) -> str:
    """Validate that a non-empty URL uses http/https with a valid host."""
    cleaned = url.strip()
    if not cleaned:
        return ""
    if any(ch.isspace() for ch in cleaned):
        raise ValueError(f"Invalid {field_label}: URL cannot contain spaces.")

    parsed = urlparse(cleaned)
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
        raise ValueError(
            f"Invalid {field_label}: must start with http:// or https:// and include a valid domain."
        )

    host = parsed.hostname or ""
    if not host or ("." not in host and host.lower() != "localhost"):
        raise ValueError(
            f"Invalid {field_label}: '{cleaned}' does not have a valid domain name."
        )
    return cleaned


@dataclass
class Project:
    """Represents a portfolio project entry stored in projects.json."""

    id: int = 0
    project_name: str = ""
    desc: str = ""
    on_git: bool = False
    is_deployed: bool = False
    git_url: str = ""
    deployement_url: str = ""
    icon_url: str = ""
    is_archived: bool = False

    def validate(self) -> None:
        """Validate required fields, URL formats, and normalize string values."""
        self.project_name = self.project_name.strip()
        self.desc = self.desc.strip()
        self.git_url = self.git_url.strip()
        self.deployement_url = self.deployement_url.strip()
        self.icon_url = self.icon_url.strip()

        if not self.project_name:
            raise ValueError("Project name cannot be empty.")

        if self.on_git and not self.git_url:
            raise ValueError("Git URL is required when 'On Git' is enabled.")
        if self.git_url:
            self.git_url = validate_url(self.git_url, "Git URL")

        if self.is_deployed and not self.deployement_url:
            raise ValueError("Deployment URL is required when 'Is Deployed' is enabled.")
        if self.deployement_url:
            self.deployement_url = validate_url(self.deployement_url, "Deployment URL")

        if self.icon_url:
            self.icon_url = validate_url(self.icon_url, "Icon URL")

    def to_dict(self) -> dict[str, Any]:
        """Serialize to the canonical projects.json schema."""
        return {
            "id": int(self.id),
            "project-name": self.project_name,
            "desc": self.desc,
            "on-git": bool(self.on_git),
            "is_deployed": bool(self.is_deployed),
            "git_url": self.git_url,
            "deployement_url": self.deployement_url,
            "icon_url": self.icon_url,
            "is_archived": bool(self.is_archived),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Project:
        """Deserialize from a dict, supporting canonical and legacy key variants."""
        return cls(
            id=int(data.get("id", 0) or 0),
            project_name=str(data.get("project-name", data.get("project_name", "")) or ""),
            desc=str(data.get("desc", "") or ""),
            on_git=bool(data.get("on-git", data.get("on_git", False))),
            is_deployed=bool(data.get("is_deployed", data.get("is_deploted", False))),
            git_url=str(data.get("git_url", "") or ""),
            deployement_url=str(
                data.get("deployement_url", data.get("deployment_url", "")) or ""
            ),
            icon_url=str(data.get("icon_url", "") or ""),
            is_archived=bool(data.get("is_archived", False)),
        )
