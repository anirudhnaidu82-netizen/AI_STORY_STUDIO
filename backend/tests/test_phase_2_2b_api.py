from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def create_project_and_chapter(name: str) -> tuple[int, int]:
    project_response = client.post("/api/projects", json={"name": name})
    assert project_response.status_code == 201
    project_id = project_response.json()["id"]
    chapter_response = client.post(
        f"/api/projects/{project_id}/chapters", json={"title": "Episode 1"}
    )
    assert chapter_response.status_code == 201
    return project_id, chapter_response.json()["id"]


def create_character(project_id: int, name: str = "Meera") -> dict:
    response = client.post(
        f"/api/projects/{project_id}/characters",
        json={"name": name, "role": "Protagonist", "visual_description": "Teal sari"},
    )
    assert response.status_code == 201
    return response.json()


def create_beat(project_id: int, chapter_id: int, title: str = "Opening") -> dict:
    response = client.post(
        f"/api/projects/{project_id}/chapters/{chapter_id}/outline-beats",
        json={"title": title, "summary": "Story moment", "estimated_duration_seconds": 30},
    )
    assert response.status_code == 201
    return response.json()


def test_character_crud_scope_and_delete_safeguard():
    project_id, chapter_id = create_project_and_chapter("Character API coverage")
    character = create_character(project_id)
    character_id = character["id"]

    listed = client.get(f"/api/projects/{project_id}/characters")
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()] == [character_id]
    assert client.get("/api/projects/999999/characters").status_code == 404

    updated = client.put(
        f"/api/projects/{project_id}/characters/{character_id}",
        json={
            "name": "Meera Revised",
            "role": "Hero",
            "visual_description": "Blue shawl",
            "personality": "Brave",
            "notes": "Keep consistent",
        },
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Meera Revised"
    assert client.put(
        f"/api/projects/999999/characters/{character_id}",
        json={"name": "Wrong owner"},
    ).status_code == 404
    assert client.post(
        f"/api/projects/{project_id}/characters", json={"name": "   "}
    ).status_code == 422

    scene = client.post(
        f"/api/projects/{project_id}/chapters/{chapter_id}/scenes",
        json={"title": "Character scene", "character_ids": [character_id]},
    )
    assert scene.status_code == 201
    blocked_delete = client.delete(
        f"/api/projects/{project_id}/characters/{character_id}"
    )
    assert blocked_delete.status_code == 409
    assert client.get(f"/api/projects/{project_id}/characters").json()[0]["id"] == character_id

    assert client.delete(
        f"/api/projects/{project_id}/chapters/{chapter_id}/scenes/{scene.json()['id']}"
    ).status_code == 204
    assert client.get(f"/api/projects/{project_id}/characters").json()[0]["id"] == character_id
    assert client.delete(
        f"/api/projects/{project_id}/characters/{character_id}"
    ).status_code == 204
    assert client.delete(
        f"/api/projects/{project_id}/characters/{character_id}"
    ).status_code == 404


def test_outline_beat_crud_ordering_and_chapter_ownership():
    project_id, chapter_id = create_project_and_chapter("Outline API coverage")
    foreign_project_id, foreign_chapter_id = create_project_and_chapter("Other outline owner")

    first = create_beat(project_id, chapter_id, "First")
    second = create_beat(project_id, chapter_id, "Second")
    foreign_beat = create_beat(foreign_project_id, foreign_chapter_id, "Foreign")
    assert [item["position"] for item in client.get(
        f"/api/projects/{project_id}/chapters/{chapter_id}/outline-beats"
    ).json()] == [1, 2]

    updated = client.put(
        f"/api/projects/{project_id}/chapters/{chapter_id}/outline-beats/{first['id']}",
        json={"title": "Revised first", "summary": "Updated", "estimated_duration_seconds": 45},
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Revised first"
    assert client.post(
        f"/api/projects/{project_id}/chapters/{chapter_id}/outline-beats",
        json={"title": "Bad time", "estimated_duration_seconds": -1},
    ).status_code == 422
    assert client.get(
        f"/api/projects/{project_id}/chapters/{foreign_chapter_id}/outline-beats"
    ).status_code == 404

    endpoint = f"/api/projects/{project_id}/chapters/{chapter_id}/outline-beats/order"
    reordered = client.patch(endpoint, json={"ordered_ids": [second["id"], first["id"]]})
    assert reordered.status_code == 200
    assert [item["id"] for item in reordered.json()] == [second["id"], first["id"]]
    for invalid_order in (
        [first["id"], first["id"]],
        [first["id"]],
        [first["id"], 999999],
        [first["id"], foreign_beat["id"]],
    ):
        assert client.patch(endpoint, json={"ordered_ids": invalid_order}).status_code == 422
    assert [item["id"] for item in client.get(
        f"/api/projects/{project_id}/chapters/{chapter_id}/outline-beats"
    ).json()] == [second["id"], first["id"]]

    assert client.put(
        f"/api/projects/{project_id}/chapters/{chapter_id}/outline-beats/{foreign_beat['id']}",
        json={"title": "No access"},
    ).status_code == 404
    assert client.delete(
        f"/api/projects/{project_id}/chapters/{chapter_id}/outline-beats/{second['id']}"
    ).status_code == 204
    assert client.delete(
        f"/api/projects/{project_id}/chapters/{chapter_id}/outline-beats/{second['id']}"
    ).status_code == 404


def test_scene_crud_relationship_validation_and_ordering():
    project_id, chapter_id = create_project_and_chapter("Scene API coverage")
    foreign_project_id, foreign_chapter_id = create_project_and_chapter("Other scene owner")
    character = create_character(project_id)
    foreign_character = create_character(foreign_project_id, "Foreign character")
    beat = create_beat(project_id, chapter_id)
    foreign_beat = create_beat(foreign_project_id, foreign_chapter_id, "Foreign beat")
    foreign_scene_response = client.post(
        f"/api/projects/{foreign_project_id}/chapters/{foreign_chapter_id}/scenes",
        json={"title": "Foreign scene"},
    )
    assert foreign_scene_response.status_code == 201

    endpoint = f"/api/projects/{project_id}/chapters/{chapter_id}/scenes"
    wrong_character = client.post(
        endpoint, json={"title": "Invalid character", "character_ids": [foreign_character["id"]]}
    )
    assert wrong_character.status_code == 422
    wrong_beat = client.post(
        endpoint, json={"title": "Invalid beat", "outline_beat_id": foreign_beat["id"]}
    )
    assert wrong_beat.status_code == 422
    assert client.post(
        endpoint, json={"title": "Negative duration", "estimated_duration_seconds": -2}
    ).status_code == 422
    assert client.post(
        endpoint, json={"title": "Repeated character", "character_ids": [character["id"], character["id"]]}
    ).status_code == 422

    first = client.post(
        endpoint,
        json={
            "title": "Courtyard",
            "summary": "At dusk",
            "outline_beat_id": beat["id"],
            "estimated_duration_seconds": 60,
            "character_ids": [character["id"]],
        },
    )
    second = client.post(endpoint, json={"title": "Road", "character_ids": []})
    assert first.status_code == second.status_code == 201
    first_scene = first.json()
    second_scene = second.json()
    assert first_scene["character_ids"] == [character["id"]]
    assert [item["position"] for item in client.get(endpoint).json()] == [1, 2]

    update = client.put(
        f"{endpoint}/{first_scene['id']}",
        json={"title": "Courtyard revised", "outline_beat_id": beat["id"], "character_ids": []},
    )
    assert update.status_code == 200
    assert update.json()["character_ids"] == []
    assert client.get(
        f"/api/projects/{project_id}/chapters/{foreign_chapter_id}/scenes"
    ).status_code == 404
    assert client.put(
        f"/api/projects/{project_id}/chapters/{chapter_id}/scenes/{second_scene['id']}",
        json={"title": "Wrong beat", "outline_beat_id": foreign_beat["id"]},
    ).status_code == 422

    order_url = f"{endpoint}/order"
    reordered = client.patch(
        order_url, json={"ordered_ids": [second_scene["id"], first_scene["id"]]}
    )
    assert reordered.status_code == 200
    assert [item["position"] for item in reordered.json()] == [1, 2]
    for invalid_order in (
        [first_scene["id"], first_scene["id"]],
        [first_scene["id"]],
        [first_scene["id"], 999999],
        [first_scene["id"], foreign_scene_response.json()["id"]],
    ):
        assert client.patch(order_url, json={"ordered_ids": invalid_order}).status_code == 422
    assert [item["id"] for item in client.get(endpoint).json()] == [
        second_scene["id"], first_scene["id"]
    ]

    assert client.delete(f"{endpoint}/{second_scene['id']}").status_code == 204
    assert client.delete(f"{endpoint}/{first_scene['id']}").status_code == 204
    assert client.delete(f"{endpoint}/{first_scene['id']}").status_code == 404
