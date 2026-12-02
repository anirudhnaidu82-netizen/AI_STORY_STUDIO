from fastapi.testclient import TestClient

from app.main import app
from app.schemas.episode_production import EpisodeProduction
from app.services.episode_production_service import EPISODE_FILE


def test_episode_production_workspace_reports_assets_and_gaps():
    response = TestClient(app).get("/api/production/ep01")
    assert response.status_code == 200
    payload = response.json()
    assert payload["episode"]["metadata"]["title"] == "THE UNFINISHED LINE"
    assert len(payload["character_readiness"]) == 4
    background = next(asset for asset in payload["assets"] if asset["id"] == "background_village_sunset")
    assert background["exists"] is True
    assert (background["width"], background["height"], background["format"]) == (1672, 941, "PNG")
    assert background["has_transparency"] is False
    assert all(item["readiness"] == "missing" for item in payload["character_readiness"])
    assert [(scene["order"], scene["title"], scene["duration_seconds"]) for scene in payload["scene_readiness"]] == [
        (1, "THE LAST ENTRY", 19), (2, "THE HOSPITAL", 19),
        (3, "THE WARNING", 20), (4, "THE UNFINISHED LINE", 20),
    ]
    assert payload["scene_readiness"][0]["dialogue"][0] == {
        "speaker": "Richard Hayes", "text": "Ethan must never find out what happened that night...",
    }
    assert payload["scene_readiness"][1]["location"] == "Hospital room"
    assert payload["validation"]["valid"] is False
    assert any("character asset" in error.lower() for error in payload["validation"]["errors"])
    assert any("background" in error.lower() for error in payload["validation"]["errors"])


def test_episode_json_uses_production_schema():
    episode = EpisodeProduction.model_validate_json(EPISODE_FILE.read_text(encoding="utf-8"))
    assert episode.rendering.width == 1080
    assert episode.rendering.height == 1920
    assert [character.name for character in episode.characters] == [
        "Richard Hayes", "Ethan Hayes", "Daniel Hayes", "Victoria Hayes",
    ]
    assert [scene.title for scene in sorted(episode.scenes, key=lambda item: item.order)] == [
        "THE LAST ENTRY", "THE HOSPITAL", "THE WARNING", "THE UNFINISHED LINE",
    ]
    assert sum(scene.duration_seconds for scene in episode.scenes) == 78
    assert all("claire_bennett" not in scene.character_ids for scene in episode.scenes)
    first_scene, _, _, last_scene = episode.scenes
    assert "prop_brass_key" in first_scene.prop_ids and "prop_brass_key" in last_scene.prop_ids
    assert "prop_leather_ledger" in first_scene.prop_ids
    assert last_scene.closing_text == "THE LAST LEDGER — EPISODE 2 COMING SOON."


def test_episode_dialogue_matches_definitive_script():
    episode = EpisodeProduction.model_validate_json(EPISODE_FILE.read_text(encoding="utf-8"))
    lines = [line.text for scene in episode.scenes for line in scene.dialogue]
    assert lines == [
        "Ethan must never find out what happened that night...",
        "No... not yet. He hasn't seen...",
        "The doctors said we should prepare for the worst.",
        "Your father isn't finished yet.",
        "What happened to him?",
        "He was working on something. Something he should have left buried.",
        "What was Dad writing before he collapsed?",
        "You need to stop digging into things you don't understand.",
        "Then explain them to me!",
        "If you find what this opens, promise me you won't judge your father until you know everything.",
        "What did you do, Dad?",
    ]


def test_episode_schema_rejects_noncontiguous_scene_order():
    import json

    data = json.loads(EPISODE_FILE.read_text(encoding="utf-8"))
    data["scenes"] = [{"id": "scene_2", "order": 2, "title": "A scene", "duration_seconds": 10}]
    try:
        EpisodeProduction.model_validate(data)
    except Exception as error:
        assert "contiguous" in str(error)
    else:
        raise AssertionError("Invalid scene ordering should fail schema validation")
