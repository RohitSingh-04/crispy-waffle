from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

MANAGER_DIR = Path(__file__).resolve().parent.parent
if str(MANAGER_DIR) not in sys.path:
    sys.path.insert(0, str(MANAGER_DIR))

from JSONHandler.insert import insert_project_raw
from JSONHandler.read import read_projects_raw, write_projects_raw
from JSONHandler.update import update_project_raw
from ProjectHandler.add_project import (
    add_project,
    add_projects_batch,
    get_project,
    list_projects,
)
from ProjectHandler.import_git import (
    GitHubImportError,
    fetch_github_candidates,
    parse_github_target,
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
from UI.server import create_app


def test_crud_and_bulk_delete_lifecycle(tmp_path: Path) -> None:
    json_file = tmp_path / "projects.json"

    assert list_projects(json_file) == []

    p1 = add_project(
        Project(
            project_name="Alpha",
            desc="First project",
            on_git=True,
            is_deployed=False,
            git_url="https://github.com/user/alpha",
        ),
        json_file,
    )
    assert p1.id == 1

    p2 = add_project(
        Project(
            project_name="Beta",
            desc="Second project",
            on_git=False,
            is_deployed=True,
            deployement_url="https://beta.example.com",
        ),
        json_file,
    )
    p3 = add_project(
        Project(
            project_name="Gamma",
            desc="Third project",
            on_git=True,
            is_deployed=True,
            git_url="https://github.com/user/gamma",
            deployement_url="https://gamma.example.com",
        ),
        json_file,
    )
    assert [p2.id, p3.id] == [2, 3]

    raw = read_projects_raw(json_file)
    assert len(raw) == 3
    assert raw[0]["project-name"] == "Alpha"
    assert raw[0]["on-git"] is True
    assert raw[1]["deployement_url"] == "https://beta.example.com"

    p1.desc = "Updated description"
    p1.is_deployed = True
    p1.deployement_url = "https://alpha.example.com"
    updated = update_project(p1, json_file)
    assert updated.desc == "Updated description"
    assert get_project(1, json_file).deployement_url == "https://alpha.example.com"

    assert remove_project(1, json_file) is True
    assert remove_project(1, json_file) is False

    deleted_bulk = remove_projects([2], json_file)
    assert deleted_bulk == 1
    assert [p.id for p in list_projects(json_file)] == [3]

    deleted_all = remove_all_projects(json_file)
    assert deleted_all == 1
    assert list_projects(json_file) == []


def test_url_and_field_validation_rules(tmp_path: Path) -> None:
    json_file = tmp_path / "projects.json"

    with pytest.raises(ValueError, match="Project name"):
        add_project(Project(project_name="   "), json_file)

    with pytest.raises(ValueError, match="Git URL"):
        add_project(Project(project_name="Test", on_git=True, git_url=""), json_file)

    with pytest.raises(ValueError, match="Invalid Git URL"):
        add_project(
            Project(project_name="Test", on_git=True, git_url="not-a-url"),
            json_file,
        )

    with pytest.raises(ValueError, match="Deployment URL"):
        add_project(
            Project(project_name="Test", is_deployed=True, deployement_url=""),
            json_file,
        )

    with pytest.raises(ValueError, match="Invalid Deployment URL"):
        add_project(
            Project(
                project_name="Test",
                is_deployed=True,
                deployement_url="ftp://invalid.example.com",
            ),
            json_file,
        )

    with pytest.raises(ValueError, match="Invalid Icon URL"):
        add_project(
            Project(project_name="Test", icon_url="https://bad host/icon.png"),
            json_file,
        )


def test_unique_id_enforcement(tmp_path: Path) -> None:
    json_file = tmp_path / "projects.json"

    add_project(Project(project_name="One"), json_file)

    with pytest.raises(ValueError, match="already exists"):
        insert_project_raw({"id": 1, "project-name": "Duplicate"}, json_file)

    with pytest.raises(ValueError, match="Duplicate project ID"):
        write_projects_raw(
            [
                {"id": 1, "project-name": "A"},
                {"id": 1, "project-name": "B"},
            ],
            json_file,
        )

    with pytest.raises(ValueError, match="Cannot change project ID"):
        update_project_raw(1, {"id": 2, "project-name": "Changed"}, json_file)


def test_parse_github_target() -> None:
    assert parse_github_target("RohitSingh-04") == ("RohitSingh-04", None)
    assert parse_github_target("https://github.com/RohitSingh-04") == (
        "RohitSingh-04",
        None,
    )
    assert parse_github_target("https://github.com/RohitSingh-04/musivan.git") == (
        "RohitSingh-04",
        "musivan",
    )
    assert parse_github_target("RohitSingh-04/musivan") == (
        "RohitSingh-04",
        "musivan",
    )


def test_fetch_github_candidates_marks_existing_and_normalizes(tmp_path: Path) -> None:
    json_file = tmp_path / "projects.json"
    add_project(
        Project(
            project_name="Existing Repo",
            desc="Already here",
            on_git=True,
            git_url="https://github.com/RohitSingh-04/existing-repo",
        ),
        json_file,
    )

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.ok = True
    mock_response.json.return_value = [
        {
            "name": "existing-repo",
            "description": "Already here",
            "html_url": "https://github.com/RohitSingh-04/existing-repo",
            "homepage": "",
            "language": "Python",
            "stargazers_count": 5,
            "fork": False,
            "updated_at": "2026-01-10T12:00:00Z",
        },
        {
            "name": "new-repo",
            "description": None,
            "html_url": "https://github.com/RohitSingh-04/new-repo",
            "homepage": "demo.example.com",
            "language": "JavaScript",
            "stargazers_count": 12,
            "fork": False,
            "updated_at": "2026-02-01T12:00:00Z",
        },
        {
            "name": "forked-repo",
            "description": "A fork",
            "html_url": "https://github.com/RohitSingh-04/forked-repo",
            "homepage": "",
            "language": "Go",
            "stargazers_count": 1,
            "fork": True,
            "updated_at": "2026-01-01T12:00:00Z",
        },
    ]

    with patch("ProjectHandler.import_git.requests.get", return_value=mock_response):
        candidates = fetch_github_candidates(
            "RohitSingh-04", include_forks=False, json_path=json_file
        )

    assert len(candidates) == 2
    assert candidates[0].already_exists is True
    assert candidates[1].already_exists is False
    assert candidates[1].project.desc == ""
    assert candidates[1].project.is_deployed is True
    assert candidates[1].project.deployement_url == "https://demo.example.com"

    candidates[1].keep = True
    candidates[1].project.desc = "Added description before import"
    kept = [c.project for c in candidates if c.keep]
    saved = add_projects_batch(kept, json_file)
    assert len(saved) == 1
    assert saved[0].id == 2
    assert saved[0].desc == "Added description before import"


def test_fetch_github_error_handling(tmp_path: Path) -> None:
    mock_response = MagicMock()
    mock_response.status_code = 404
    mock_response.ok = False

    with patch("ProjectHandler.import_git.requests.get", return_value=mock_response):
        with pytest.raises(GitHubImportError, match="404"):
            fetch_github_candidates("nonexistent-user", json_path=tmp_path / "p.json")


def test_fastapi_endpoints_and_ui_serving(tmp_path: Path) -> None:
    json_file = tmp_path / "projects.json"
    client = TestClient(create_app(json_file))

    # Serves modern UI assets
    assert client.get("/").status_code == 200
    assert client.get("/static/styles.css").status_code == 200
    assert client.get("/static/app.js").status_code == 200

    # Validation rejects invalid URLs
    bad = client.post(
        "/api/projects",
        json={"project-name": "Bad", "on-git": True, "git_url": "bad-url"},
    )
    assert bad.status_code == 422

    # Create, update, bulk delete, delete all
    r1 = client.post(
        "/api/projects",
        json={
            "project-name": "One",
            "desc": "Desc 1",
            "on-git": True,
            "git_url": "https://github.com/RohitSingh-04/one",
        },
    )
    assert r1.status_code == 201
    id1 = r1.json()["id"]

    r2 = client.post(
        "/api/projects",
        json={
            "project-name": "Two",
            "desc": "Desc 2",
            "is_deployed": True,
            "deployement_url": "https://two.example.com",
        },
    )
    assert r2.status_code == 201
    id2 = r2.json()["id"]
    assert id1 != id2

    upd = client.put(
        f"/api/projects/{id1}",
        json={"project-name": "One Updated", "desc": "New desc", "on-git": False},
    )
    assert upd.status_code == 200
    assert upd.json()["project-name"] == "One Updated"

    # GitHub import blocks duplicates with 409
    dup = client.post(
        "/api/github/import",
        json={
            "projects": [
                {
                    "project-name": "one-updated",
                    "on-git": True,
                    "git_url": "https://github.com/RohitSingh-04/one",
                }
            ]
        },
    )
    assert dup.status_code == 409

    # Reorder swaps sequence in projects.json and renumbers IDs 1..N
    reordered = client.put("/api/projects/reorder", json={"ordered_ids": [id2, id1]})
    assert reordered.status_code == 200
    items = reordered.json()["projects"]
    assert [p["project-name"] for p in items] == ["Two", "One Updated"]
    assert [p["id"] for p in items] == [1, 2]
    persisted = read_projects_raw(json_file)
    assert [p["project-name"] for p in persisted] == ["Two", "One Updated"]
    assert [p["id"] for p in persisted] == [1, 2]

    # Invalid reorder payloads are rejected with 422
    assert (
        client.put("/api/projects/reorder", json={"ordered_ids": [1, 1]}).status_code
        == 422
    )
    assert (
        client.put("/api/projects/reorder", json={"ordered_ids": [1]}).status_code
        == 422
    )

    # Archive and unarchive via PATCH /api/projects/{id}/archive
    arch = client.patch("/api/projects/1/archive", json={"is_archived": True})
    assert arch.status_code == 200
    assert arch.json()["is_archived"] is True

    unarch = client.patch("/api/projects/1/archive", json={"is_archived": False})
    assert unarch.status_code == 200
    assert unarch.json()["is_archived"] is False

    # Bulk delete & delete all
    bulk = client.post("/api/projects/bulk-delete", json={"ids": [1]})
    assert bulk.status_code == 200
    assert bulk.json()["deleted_count"] == 1

    wipe = client.delete("/api/projects")
    assert wipe.status_code == 200
    assert wipe.json()["deleted_count"] == 1
    assert client.get("/api/projects").json()["projects"] == []


def test_reorder_and_archive_projects_direct(tmp_path: Path) -> None:
    json_file = tmp_path / "projects.json"
    p1 = add_project(Project(project_name="First"), json_file)
    p2 = add_project(Project(project_name="Second"), json_file)
    p3 = add_project(Project(project_name="Third"), json_file)

    archived = set_project_archived(p2.id, True, json_file)
    assert archived.is_archived is True
    restored = set_project_archived(p2.id, False, json_file)
    assert restored.is_archived is False

    result = reorder_projects([p3.id, p1.id, p2.id], json_file)
    assert [(p.id, p.project_name) for p in result] == [
        (1, "Third"),
        (2, "First"),
        (3, "Second"),
    ]


def test_real_projects_json_is_valid() -> None:
    real_json = MANAGER_DIR / "projects.json"
    data = json.loads(real_json.read_text(encoding="utf-8"))
    assert isinstance(data, list)
    assert len(data) >= 1
    seen_ids = set()
    for item in data:
        assert "is_archived" in item
        proj = Project.from_dict(item)
        proj.validate()
        assert proj.id not in seen_ids
        seen_ids.add(proj.id)
