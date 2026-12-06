from __future__ import annotations

from pathlib import Path

from JSONHandler.update import reorder_projects_raw, update_project_raw
from ProjectHandler.models import Project


def update_project(project: Project, json_path: str | Path | None = None) -> Project:
    """Validate and update an existing project in projects.json."""
    if int(project.id) <= 0:
        raise ValueError("A valid positive project ID is required for update.")
    project.validate()
    saved = update_project_raw(project.id, project.to_dict(), json_path)
    return Project.from_dict(saved)


def set_project_archived(
    project_id: int, is_archived: bool, json_path: str | Path | None = None
) -> Project:
    """Archive or unarchive an existing project by ID."""
    if int(project_id) <= 0:
        raise ValueError("A valid positive project ID is required.")
    saved = update_project_raw(
        project_id, {"is_archived": bool(is_archived)}, json_path
    )
    return Project.from_dict(saved)


def reorder_projects(
    ordered_ids: list[int], json_path: str | Path | None = None
) -> list[Project]:
    """Persist a new project order and renumber IDs sequentially (1..N)."""
    saved = reorder_projects_raw(ordered_ids, json_path)
    return [Project.from_dict(item) for item in saved]
