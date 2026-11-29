import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import WORKSPACE_DIR
from app.core.database import engine
from app.main import app

client = TestClient(app)


def test_database_uses_temporary_file():
    database_path = Path(engine.url.database).resolve()
    application_database_path = (WORKSPACE_DIR / "ai_story_studio.db").resolve()

    assert database_path != application_database_path
    assert database_path.is_relative_to(Path(tempfile.gettempdir()).resolve())


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_create_and_list_project():
    payload = {"name": "Test Story", "description": "A foundation test project"}

    create_response = client.post("/api/projects", json=payload)
    assert create_response.status_code == 201

    list_response = client.get("/api/projects")
    assert list_response.status_code == 200
    assert any(project["name"] == "Test Story" for project in list_response.json())


def test_project_can_be_opened_and_edited():
    create_response = client.post(
        "/api/projects",
        json={"name": "Project Before Edit", "description": "Original description"},
    )
    project_id = create_response.json()["id"]

    open_response = client.get(f"/api/projects/{project_id}")
    assert open_response.status_code == 200
    assert open_response.json()["name"] == "Project Before Edit"

    update_response = client.put(
        f"/api/projects/{project_id}",
        json={"name": "Project After Edit", "description": "Updated description"},
    )
    assert update_response.status_code == 200
    assert update_response.json()["name"] == "Project After Edit"
    assert update_response.json()["description"] == "Updated description"

    assert client.get("/api/projects/999999").status_code == 404
    assert client.post("/api/projects", json={"name": "   "}).status_code == 422


def test_chapter_create_list_edit_and_delete():
    project_response = client.post(
        "/api/projects",
        json={"name": "Chapter CRUD Project", "description": ""},
    )
    project_id = project_response.json()["id"]

    first_response = client.post(
        f"/api/projects/{project_id}/chapters",
        json={"title": "Opening", "content": "The story begins."},
    )
    second_response = client.post(
        f"/api/projects/{project_id}/chapters",
        json={"title": "Crossroads", "content": ""},
    )
    assert first_response.status_code == 201
    assert second_response.status_code == 201

    first_chapter = first_response.json()
    second_chapter = second_response.json()
    assert first_chapter["position"] == 1
    assert second_chapter["position"] == 2

    list_response = client.get(f"/api/projects/{project_id}/chapters")
    assert [chapter["title"] for chapter in list_response.json()] == ["Opening", "Crossroads"]

    update_response = client.put(
        f"/api/projects/{project_id}/chapters/{first_chapter['id']}",
        json={"title": "The Beginning", "content": "Revised text."},
    )
    assert update_response.status_code == 200
    assert update_response.json()["title"] == "The Beginning"
    assert update_response.json()["content"] == "Revised text."

    assert client.put(
        f"/api/projects/{project_id}/chapters/{first_chapter['id']}",
        json={"title": "  ", "content": ""},
    ).status_code == 422
    assert client.get("/api/projects/999999/chapters").status_code == 404

    delete_response = client.delete(
        f"/api/projects/{project_id}/chapters/{second_chapter['id']}"
    )
    assert delete_response.status_code == 204
    assert [chapter["id"] for chapter in client.get(
        f"/api/projects/{project_id}/chapters"
    ).json()] == [first_chapter["id"]]
    assert client.delete(
        f"/api/projects/{project_id}/chapters/{second_chapter['id']}"
    ).status_code == 404
