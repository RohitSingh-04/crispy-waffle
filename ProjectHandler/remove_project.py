from __future__ import annotations

from pathlib import Path

from JSONHandler.delete import (
    delete_all_projects_raw,
    delete_project_raw,
    delete_projects_raw,
)


def remove_project(project_id: int, json_path: str | Path | None = None) -> bool:
    """Delete a single project by ID from projects.json."""
    return delete_project_raw(project_id, json_path)


def remove_projects(
    project_ids: list[int], json_path: str | Path | None = None
) -> int:
    """Delete multiple projects by ID from projects.json."""
    return delete_projects_raw(project_ids, json_path)


def remove_all_projects(json_path: str | Path | None = None) -> int:
    """Delete every project from projects.json."""
    return delete_all_projects_raw(json_path)
