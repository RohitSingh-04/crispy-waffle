from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import Body, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from JSONHandler.read import resolve_json_path
from ProjectHandler.add_project import add_project, add_projects_batch, list_projects
from ProjectHandler.import_git import (
    GitHubImportError,
    build_existing_lookup,
    fetch_github_candidates,
    is_existing_project,
)
from ProjectHandler.models import Project
from ProjectHandler.remove_project import (
    remove_all_projects,
    remove_project,
    remove_projects,
)
from ProjectHandler.update_project import (
    reorder_projects,
    set_project_archived,
    update_project,
)

WEB_DIR = Path(__file__).resolve().parent / "web"


class BulkDeleteRequest(BaseModel):
    ids: list[int]


class ReorderRequest(BaseModel):
    ordered_ids: list[int]


class ArchiveRequest(BaseModel):
    is_archived: bool


class GitHubFetchRequest(BaseModel):
    target: str
    token: str = ""
    include_forks: bool = False


class GitHubImportRequest(BaseModel):
    projects: list[dict[str, Any]]


def create_app(json_path: str | Path | None = None) -> FastAPI:
    """Create and configure the FastAPI app for PortfolioProjectManager."""
    resolved_path = resolve_json_path(json_path)

    app = FastAPI(title="Portfolio Project Manager", version="2.0.0")
    if WEB_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")

    @app.get("/", include_in_schema=False)
    def serve_index() -> FileResponse:
        return FileResponse(WEB_DIR / "index.html")

    @app.get("/api/projects")
    def api_list_projects() -> dict[str, Any]:
        projects = list_projects(resolved_path)
        return {
            "projects": [p.to_dict() for p in projects],
            "json_path": str(resolved_path),
        }

    @app.post("/api/projects", status_code=201)
    def api_create_project(payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
        try:
            project = Project.from_dict(payload)
            project.id = 0
            saved = add_project(project, resolved_path)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return saved.to_dict()

    @app.put("/api/projects/reorder")
    def api_reorder_projects(body: ReorderRequest) -> dict[str, Any]:
        try:
            reordered = reorder_projects(body.ordered_ids, resolved_path)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return {"projects": [p.to_dict() for p in reordered]}

    @app.put("/api/projects/{project_id}")
    def api_update_project(
        project_id: int, payload: dict[str, Any] = Body(...)
    ) -> dict[str, Any]:
        try:
            project = Project.from_dict(payload)
            project.id = project_id
            updated = update_project(project, resolved_path)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return updated.to_dict()

    @app.patch("/api/projects/{project_id}/archive")
    def api_archive_project(project_id: int, body: ArchiveRequest) -> dict[str, Any]:
        try:
            updated = set_project_archived(
                project_id, body.is_archived, resolved_path
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return updated.to_dict()

    @app.delete("/api/projects/{project_id}")
    def api_delete_project(project_id: int) -> dict[str, Any]:
        deleted = remove_project(project_id, resolved_path)
        if not deleted:
            raise HTTPException(
                status_code=404, detail=f"Project with id {project_id} not found."
            )
        return {"deleted": project_id}

    @app.post("/api/projects/bulk-delete")
    def api_bulk_delete(body: BulkDeleteRequest) -> dict[str, Any]:
        count = remove_projects(body.ids, resolved_path)
        return {"deleted_count": count}

    @app.delete("/api/projects")
    def api_delete_all() -> dict[str, Any]:
        count = remove_all_projects(resolved_path)
        return {"deleted_count": count}

    @app.post("/api/github/fetch")
    def api_github_fetch(body: GitHubFetchRequest) -> dict[str, Any]:
        try:
            candidates = fetch_github_candidates(
                target=body.target,
                token=body.token or None,
                include_forks=body.include_forks,
                json_path=resolved_path,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except GitHubImportError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        return {
            "candidates": [
                {
                    "project": c.project.to_dict(),
                    "language": c.language,
                    "stars": c.stars,
                    "is_fork": c.is_fork,
                    "updated_at": c.updated_at,
                    "already_exists": c.already_exists,
                }
                for c in candidates
            ]
        }

    @app.post("/api/github/import", status_code=201)
    def api_github_import(body: GitHubImportRequest) -> dict[str, Any]:
        if not body.projects:
            raise HTTPException(
                status_code=422, detail="Select at least one new project to import."
            )

        existing_urls, existing_keys = build_existing_lookup(
            list_projects(resolved_path)
        )
        batch: list[Project] = []

        for raw in body.projects:
            try:
                project = Project.from_dict(raw)
                project.id = 0
                project.validate()
            except ValueError as exc:
                raise HTTPException(
                    status_code=422,
                    detail=f"Invalid project '{raw.get('project-name', '')}': {exc}",
                ) from exc

            if is_existing_project(
                project.project_name, project.git_url, existing_urls, existing_keys
            ):
                raise HTTPException(
                    status_code=409,
                    detail=f"'{project.project_name}' already exists in projects.json and cannot be added again.",
                )

            batch.append(project)

        saved = add_projects_batch(batch, resolved_path)
        return {"imported": [p.to_dict() for p in saved]}

    return app
