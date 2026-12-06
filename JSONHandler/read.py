from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

DEFAULT_JSON_PATH = Path(__file__).resolve().parent.parent / "projects.json"


def resolve_json_path(json_path: str | Path | None = None) -> Path:
    """Return the resolved path to projects.json."""
    return Path(json_path) if json_path is not None else DEFAULT_JSON_PATH


def ensure_json_file(json_path: str | Path | None = None) -> Path:
    """Create an empty JSON list file if it does not already exist."""
    path = resolve_json_path(json_path)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("[]\n", encoding="utf-8")
    return path


def ensure_unique_ids(projects: list[dict[str, Any]]) -> None:
    """Raise ValueError if any two projects have the same ID or an invalid ID."""
    seen: set[int] = set()
    for item in projects:
        raw_id = item.get("id")
        try:
            proj_id = int(raw_id)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Invalid project ID: {raw_id!r}") from exc
        if proj_id <= 0:
            raise ValueError(f"Project ID must be a positive integer, got {proj_id}.")
        if proj_id in seen:
            raise ValueError(f"Duplicate project ID detected: {proj_id}.")
        seen.add(proj_id)


def read_projects_raw(json_path: str | Path | None = None) -> list[dict[str, Any]]:
    """Read raw project dictionaries from projects.json."""
    path = ensure_json_file(json_path)
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        return []
    data = json.loads(text)
    if not isinstance(data, list):
        raise ValueError(f"Expected a JSON array in {path}, got {type(data).__name__}.")
    return [item for item in data if isinstance(item, dict)]


def write_projects_raw(
    projects: list[dict[str, Any]], json_path: str | Path | None = None
) -> Path:
    """Validate ID uniqueness and atomically write project dictionaries to projects.json."""
    ensure_unique_ids(projects)
    path = resolve_json_path(json_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=".projects_", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(projects, handle, indent=4, ensure_ascii=False)
            handle.write("\n")
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise
    return path


def get_next_id(projects: list[dict[str, Any]]) -> int:
    """Compute the next available positive integer ID."""
    max_id = 0
    for item in projects:
        try:
            max_id = max(max_id, int(item.get("id", 0) or 0))
        except (TypeError, ValueError):
            continue
    return max_id + 1


def get_project_by_id(
    project_id: int, json_path: str | Path | None = None
) -> dict[str, Any] | None:
    """Find a single raw project dictionary by ID."""
    for item in read_projects_raw(json_path):
        if int(item.get("id", 0) or 0) == int(project_id):
            return item
    return None
