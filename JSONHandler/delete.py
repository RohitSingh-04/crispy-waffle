from __future__ import annotations

from pathlib import Path

from JSONHandler.read import read_projects_raw, write_projects_raw


def delete_project_raw(project_id: int, json_path: str | Path | None = None) -> bool:
    """Delete a project entry by ID. Returns True if deleted, False if not found."""
    return delete_projects_raw([project_id], json_path) > 0


def delete_projects_raw(
    project_ids: list[int], json_path: str | Path | None = None
) -> int:
    """Delete multiple projects by ID in a single atomic write. Returns deleted count."""
    targets = {int(pid) for pid in project_ids}
    if not targets:
        return 0

    projects = read_projects_raw(json_path)
    remaining = [item for item in projects if int(item.get("id", 0) or 0) not in targets]
    deleted_count = len(projects) - len(remaining)
    if deleted_count > 0:
        write_projects_raw(remaining, json_path)
    return deleted_count


def delete_all_projects_raw(json_path: str | Path | None = None) -> int:
    """Delete all projects from projects.json. Returns count removed."""
    projects = read_projects_raw(json_path)
    count = len(projects)
    if count > 0:
        write_projects_raw([], json_path)
    return count
