from __future__ import annotations

from pathlib import Path
from typing import Any

from JSONHandler.read import read_projects_raw, write_projects_raw


def update_project_raw(
    project_id: int, updated_data: dict[str, Any], json_path: str | Path | None = None
) -> dict[str, Any]:
    """Update an existing project entry by ID and persist to projects.json."""
    projects = read_projects_raw(json_path)
    target_id = int(project_id)

    incoming_id = updated_data.get("id")
    if incoming_id is not None and int(incoming_id) != target_id:
        raise ValueError(
            f"Cannot change project ID from {target_id} to {incoming_id}."
        )

    for idx, item in enumerate(projects):
        if int(item.get("id", 0) or 0) == target_id:
            merged = dict(item)
            merged.update(updated_data)
            merged["id"] = target_id
            projects[idx] = merged
            write_projects_raw(projects, json_path)
            return merged

    raise KeyError(f"Project with id {project_id} not found.")


def reorder_projects_raw(
    ordered_ids: list[int], json_path: str | Path | None = None
) -> list[dict[str, Any]]:
    """Reorder projects according to ordered_ids and reassign sequential IDs (1..N)."""
    projects = read_projects_raw(json_path)
    by_id = {int(item.get("id", 0) or 0): item for item in projects}

    normalized_ids = [int(pid) for pid in ordered_ids]
    if len(normalized_ids) != len(set(normalized_ids)):
        raise ValueError("Duplicate project IDs provided in reorder request.")
    if set(normalized_ids) != set(by_id.keys()):
        raise ValueError(
            "Reorder list must include every existing project ID exactly once."
        )

    reordered: list[dict[str, Any]] = []
    for new_id, old_id in enumerate(normalized_ids, start=1):
        record = dict(by_id[old_id])
        record["id"] = new_id
        reordered.append(record)

    write_projects_raw(reordered, json_path)
    return reordered
