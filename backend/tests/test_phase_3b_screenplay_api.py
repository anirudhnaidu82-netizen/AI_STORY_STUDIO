from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def create_scene(name: str) -> tuple[int, int, int]:
    project_response = client.post("/api/projects", json={"name": name})
    assert project_response.status_code == 201
    project_id = project_response.json()["id"]
    chapter_response = client.post(
        f"/api/projects/{project_id}/chapters", json={"title": "Episode"}
    )
    assert chapter_response.status_code == 201
    chapter_id = chapter_response.json()["id"]
    scene_response = client.post(
        f"/api/projects/{project_id}/chapters/{chapter_id}/scenes",
        json={"title": "Scene"},
    )
    assert scene_response.status_code == 201
    return project_id, chapter_id, scene_response.json()["id"]


def create_character(project_id: int, name: str = "Speaker") -> int:
    response = client.post(
        f"/api/projects/{project_id}/characters", json={"name": name}
    )
    assert response.status_code == 201
    return response.json()["id"]


def screenplay_url(project_id: int, chapter_id: int, scene_id: int) -> str:
    return f"/api/projects/{project_id}/chapters/{chapter_id}/scenes/{scene_id}/screenplay"


def test_screenplay_crud_preserves_all_language_labels_and_entry_types():
    project_id, chapter_id, scene_id = create_scene("Screenplay CRUD API")
    character_id = create_character(project_id)
    url = screenplay_url(project_id, chapter_id, scene_id)
    cases = [
        ("scene_description", "te", "పాత ఇల్లు. బయట వర్షం కురుస్తోంది."),
        ("action", "en", "She opens the door.\nA bell rings!"),
        ("dialogue", "hi", "नमस्ते, सीता! तुम कैसी हो?"),
        ("dialogue", "te-en", "నమస్కారం, Meera! ఎలా ఉన్నావు?"),
        ("dialogue", "hi-en", "नमस्ते, Meera! How are you?"),
        ("dialogue", "te-hi", "నమస్తే, सीता! ఎలా ఉన్నావు?"),
        ("dialogue", "te-hi-en", "నమస్తే, सीता — hello!\nఏమిటి? ठीक है..."),
        ("narration", "en", "A quiet pause."),
        ("transition", "hi", "धीरे-धीरे अंधेरा छा जाता है…"),
    ]

    created = []
    for entry_type, language_code, content in cases:
        response = client.post(
            url,
            json={
                "entry_type": entry_type,
                "content": content,
                "language_code": language_code,
                "character_id": character_id if entry_type == "dialogue" else None,
            },
        )
        assert response.status_code == 201, response.text
        created.append(response.json())

    listed = client.get(url)
    assert listed.status_code == 200
    entries = listed.json()
    assert [item["entry_type"] for item in entries] == [case[0] for case in cases]
    assert [item["language_code"] for item in entries] == [case[1] for case in cases]
    assert [item["content"] for item in entries] == [case[2] for case in cases]
    assert [item["position"] for item in entries] == list(range(1, len(cases) + 1))
    assert entries[0]["character_id"] is None
    assert entries[2]["character_id"] == character_id

    updated_content = "(धीरे से) — నమస్కారం!\n‘Hello…’\nक्या तुम सुन रहे हो?"
    updated = client.put(
        f"{url}/{created[0]['id']}",
        json={
            "entry_type": "dialogue",
            "content": updated_content,
            "character_id": character_id,
            "language_code": "hi-en",
        },
    )
    assert updated.status_code == 200
    assert updated.json()["content"] == updated_content
    assert updated.json()["character_id"] == character_id

    deleted_id = created[-1]["id"]
    assert client.delete(f"{url}/{deleted_id}").status_code == 204
    assert client.delete(f"{url}/{deleted_id}").status_code == 404
    assert deleted_id not in [item["id"] for item in client.get(url).json()]


def test_screenplay_validates_project_chapter_scene_character_and_schema_scope():
    project_id, chapter_id, scene_id = create_scene("Primary screenplay owner")
    foreign_project_id, foreign_chapter_id, foreign_scene_id = create_scene(
        "Foreign screenplay owner"
    )
    foreign_character_id = create_character(foreign_project_id, "Foreign speaker")
    url = screenplay_url(project_id, chapter_id, scene_id)
    valid_dialogue = {
        "entry_type": "dialogue",
        "content": "Hello!\nనమస్కారం! नमस्ते!",
        "language_code": "te-hi-en",
    }

    assert client.get(screenplay_url(999999, chapter_id, scene_id)).status_code == 404
    assert client.get(screenplay_url(project_id, 999999, scene_id)).status_code == 404
    assert client.get(screenplay_url(project_id, chapter_id, foreign_scene_id)).status_code == 404
    assert client.post(
        url, json={**valid_dialogue, "character_id": foreign_character_id}
    ).status_code == 422
    assert client.post(url, json={**valid_dialogue, "character_id": 999999}).status_code == 422
    assert client.post(
        url,
        json={**valid_dialogue, "entry_type": "action", "character_id": foreign_character_id},
    ).status_code == 422
    assert client.post(
        url, json={**valid_dialogue, "entry_type": "description"}
    ).status_code == 422
    assert client.post(
        url, json={**valid_dialogue, "language_code": "fr"}
    ).status_code == 422
    assert client.post(
        url, json={**valid_dialogue, "estimated_duration_seconds": 30}
    ).status_code == 422

    created = client.post(url, json=valid_dialogue)
    assert created.status_code == 201
    entry_id = created.json()["id"]
    assert client.put(
        f"{screenplay_url(project_id, foreign_chapter_id, scene_id)}/{entry_id}",
        json=valid_dialogue,
    ).status_code == 404
    assert client.put(
        f"{screenplay_url(project_id, chapter_id, foreign_scene_id)}/{entry_id}",
        json=valid_dialogue,
    ).status_code == 404
    assert client.delete(
        f"{screenplay_url(project_id, chapter_id, foreign_scene_id)}/{entry_id}"
    ).status_code == 404
    assert client.patch(
        f"{screenplay_url(project_id, chapter_id, foreign_scene_id)}/order",
        json={"ordered_ids": [entry_id]},
    ).status_code == 404


def test_screenplay_ordering_is_persisted_and_rejects_duplicate_missing_and_foreign_ids():
    project_id, chapter_id, scene_id = create_scene("Screenplay ordering")
    _same_project, same_chapter, other_scene_id = create_scene("Other screenplay scene")
    url = screenplay_url(project_id, chapter_id, scene_id)
    other_url = screenplay_url(_same_project, same_chapter, other_scene_id)
    payload = {"entry_type": "action", "language_code": "en"}

    first = client.post(url, json={**payload, "content": "First"}).json()
    second = client.post(url, json={**payload, "content": "Second"}).json()
    third = client.post(url, json={**payload, "content": "Third"}).json()
    foreign = client.post(other_url, json={**payload, "content": "Foreign scene entry"}).json()
    order_url = f"{url}/order"

    reordered = client.patch(
        order_url,
        json={"ordered_ids": [third["id"], first["id"], second["id"]]},
    )
    assert reordered.status_code == 200
    assert [item["id"] for item in reordered.json()] == [third["id"], first["id"], second["id"]]
    assert [item["position"] for item in reordered.json()] == [1, 2, 3]

    invalid_orders = [
        [first["id"], first["id"], third["id"]],
        [first["id"], third["id"]],
        [first["id"], third["id"], 999999],
        [first["id"], third["id"], foreign["id"]],
    ]
    for ordered_ids in invalid_orders:
        assert client.patch(order_url, json={"ordered_ids": ordered_ids}).status_code == 422
    assert [item["id"] for item in client.get(url).json()] == [
        third["id"], first["id"], second["id"]
    ]


def test_scene_delete_returns_conflict_until_screenplay_entries_are_removed():
    project_id, chapter_id, scene_id = create_scene("Protected screenplay scene")
    scene_url = f"/api/projects/{project_id}/chapters/{chapter_id}/scenes/{scene_id}"
    screenplay = screenplay_url(project_id, chapter_id, scene_id)
    content = "नमस्ते!\nనమస్కారం!"
    created = client.post(
        screenplay,
        json={"entry_type": "dialogue", "content": content, "language_code": "te-hi"},
    )
    assert created.status_code == 201

    blocked = client.delete(scene_url)
    assert blocked.status_code == 409
    assert "screenplay entries" in blocked.json()["detail"]
    assert client.get(screenplay).json()[0]["content"] == content

    assert client.delete(f"{screenplay}/{created.json()['id']}").status_code == 204
    assert client.delete(scene_url).status_code == 204
    assert client.get(screenplay).status_code == 404
