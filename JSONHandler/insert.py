from __future__ import annotations

from pathlib import Path
from typing import Any

from JSONHandler.read import get_next_id, read_projects_raw, write_projects_raw


def insert_project_raw(
    project_data: dict[str, Any], json_path: str | Path | None = None
) -> dict[str, Any]:
    """Insert a single project dict, assigning the next unique ID if unset."""
    projects = read_projects_raw(json_path)
    existing_ids = {int(p.get("id", 0) or 0) for p in projects}
    record = dict(project_data)

    raw_id = int(record.get("id", 0) or 0)
    if raw_id <= 0:
        record["id"] = get_next_id(projects)
    elif raw_id in existing_ids:
        raise ValueError(f"A project with ID {raw_id} already exists.")

    projects.append(record)
    write_projects_raw(projects, json_path)
    return record


def insert_projects_raw(
    project_items: list[dict[str, Any]], json_path: str | Path | None = None
) -> list[dict[str, Any]]:
    """Insert multiple project dicts in a single atomic write with unique IDs."""
    if not project_items:
        return []
    projects = read_projects_raw(json_path)
    next_id = get_next_id(projects)
    existing_ids = {int(p.get("id", 0) or 0) for p in projects}
    inserted: list[dict[str, Any]] = []

    for item in project_items:
        record = dict(item)
        item_id = int(record.get("id", 0) or 0)
        if item_id <= 0:
            while next_id in existing_ids:
                next_id += 1
            record["id"] = next_id
            next_id += 1
        elif item_id in existing_ids:
            raise ValueError(f"A project with ID {item_id} already exists.")

        existing_ids.add(int(record["id"]))
        projects.append(record)
        inserted.append(record)

    write_projects_raw(projects, json_path)
    return inserted
