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
