from __future__ import annotations

from pathlib import Path

from JSONHandler.insert import insert_project_raw, insert_projects_raw
from JSONHandler.read import get_project_by_id, read_projects_raw
from ProjectHandler.models import Project


def list_projects(json_path: str | Path | None = None) -> list[Project]:
    """Load all projects from projects.json as Project instances."""
    return [Project.from_dict(item) for item in read_projects_raw(json_path)]


def get_project(project_id: int, json_path: str | Path | None = None) -> Project | None:
    """Load a single project by ID, or return None if not found."""
    raw = get_project_by_id(project_id, json_path)
    return Project.from_dict(raw) if raw is not None else None


def add_project(project: Project, json_path: str | Path | None = None) -> Project:
    """Validate and persist a new Project into projects.json."""
    project.validate()
    saved = insert_project_raw(project.to_dict(), json_path)
    return Project.from_dict(saved)


def add_projects_batch(
    projects: list[Project], json_path: str | Path | None = None
) -> list[Project]:
    """Validate and persist multiple new Projects atomically."""
    if not projects:
        return []
    payloads = []
    for project in projects:
        project.validate()
        payloads.append(project.to_dict())
    saved = insert_projects_raw(payloads, json_path)
    return [Project.from_dict(item) for item in saved]
