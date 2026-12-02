import pytest
from pydantic import ValidationError
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

from app.core.database import Base, SessionLocal, engine
from app.main import app  # noqa: F401 - registers every model before create_all()
from app.models.chapter import Chapter
from app.models.character import Character
from app.models.project import Project
from app.models.scene import Scene
from app.models.screenplay_entry import ScreenplayEntry
from app.schemas.screenplay_entry import ScreenplayEntryCreate


def create_scene_and_character(db, project_name: str):
    project = Project(name=project_name, description="")
    db.add(project)
    db.flush()
    chapter = Chapter(project_id=project.id, title="Episode", content="", position=1)
    character = Character(project_id=project.id, name="Speaker")
    db.add_all([chapter, character])
    db.flush()
    scene = Scene(chapter_id=chapter.id, position=1, title="Interior")
    db.add(scene)
    db.flush()
    return project, chapter, scene, character


def test_screenplay_table_is_registered_and_created():
    assert "screenplay_entries" in inspect(engine).get_table_names()
    assert "screenplay_entries" in Base.metadata.tables


def test_unicode_and_mixed_script_content_round_trips_exactly_in_scene_order():
    entries = [
        ("te", "నా పేరు సీత. ఎలా ఉన్నావు?"),
        ("en", "Hello, Seetha! How are you?"),
        ("te-en", "నమస్కారం, Seetha! ఎలా ఉన్నావు?"),
        ("hi", "नमस्ते, सीता! तुम कैसी हो?"),
        ("hi-en", "नमस्ते, Seetha! कैसे हो?"),
        ("te-hi", "నమస్తే, सीता! ఎలా ఉన్నావు?"),
        ("te-hi-en", "నమస్తే, सीता — hello!\nఏమిటి? ठीक है..."),
    ]

    with SessionLocal() as db:
        _project, _chapter, scene, character = create_scene_and_character(
            db, "Unicode screenplay test"
        )
        for position, (language_code, content) in enumerate(entries, start=1):
            db.add(
                ScreenplayEntry(
                    scene_id=scene.id,
                    entry_type="dialogue",
                    content=content,
                    character_id=character.id,
                    position=position,
                    language_code=language_code,
                )
            )
        db.commit()
        scene_id = scene.id

        retrieved = (
            db.query(ScreenplayEntry)
            .filter(ScreenplayEntry.scene_id == scene_id)
            .order_by(ScreenplayEntry.position)
            .all()
        )
        assert [(entry.language_code, entry.content) for entry in retrieved] == entries
        assert [entry.position for entry in retrieved] == list(range(1, len(entries) + 1))
        assert all(entry.character.name == "Speaker" for entry in retrieved)


def test_content_preserves_punctuation_and_multiline_text_without_normalization():
    content = "(धीरे से) — నమస్కారం!\n‘Hello…’\nक्या तुम सुन रहे हो?"
    payload = ScreenplayEntryCreate(
        entry_type="dialogue",
        content=content,
        language_code="hi-en",
    )
    assert payload.content == content
    assert payload.model_dump()["content"] == content

    with SessionLocal() as db:
        _project, _chapter, scene, _character = create_scene_and_character(
            db, "Multiline screenplay test"
        )
        entry = ScreenplayEntry(
            scene_id=scene.id,
            entry_type=payload.entry_type,
            content=payload.content,
            character_id=payload.character_id,
            position=1,
            language_code=payload.language_code,
        )
        db.add(entry)
        db.commit()
        db.refresh(entry)
        assert entry.content == content


def test_language_codes_and_entry_types_are_validated_but_text_is_not_script_limited():
    payload = ScreenplayEntryCreate(
        entry_type="dialogue",
        content="Hello, नमस्ते, నమస్కారం!",
        language_code="en",
    )
    assert payload.content == "Hello, नमस्ते, నమస్కారం!"

    with pytest.raises(ValidationError):
        ScreenplayEntryCreate(entry_type="dialogue", content="x", language_code="fr")
    with pytest.raises(ValidationError):
        ScreenplayEntryCreate(entry_type="unknown", content="x", language_code="te")
    with pytest.raises(ValidationError):
        ScreenplayEntryCreate(
            entry_type="action", content="Walks in.", language_code="en", character_id=4
        )


def test_cross_project_character_reference_is_rejected_by_database():
    with SessionLocal() as db:
        _project, _chapter, scene, _same_project_character = create_scene_and_character(
            db, "Scene project"
        )
        other_project, _other_chapter, _other_scene, other_character = (
            create_scene_and_character(db, "Character project")
        )
        db.commit()

        db.add(
            ScreenplayEntry(
                scene_id=scene.id,
                entry_type="dialogue",
                content="This reference must fail.",
                character_id=other_character.id,
                position=1,
                language_code="en",
            )
        )
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()
        assert db.get(Project, other_project.id) is not None


def test_safe_deletion_preserves_dialogue_and_restricts_scene_deletion():
    with SessionLocal() as db:
        _project, _chapter, scene, character = create_scene_and_character(
            db, "Safe deletion screenplay test"
        )
        entry = ScreenplayEntry(
            scene_id=scene.id,
            entry_type="dialogue",
            content="नमस्ते!\nనమస్కారం!",
            character_id=character.id,
            position=1,
            language_code="te-hi",
        )
        db.add(entry)
        db.commit()
        entry_id, scene_id = entry.id, scene.id

        db.delete(character)
        db.commit()
        saved = db.get(ScreenplayEntry, entry_id)
        assert saved.character_id is None
        assert saved.content == "नमस्ते!\nనమస్కారం!"

        db.delete(db.get(Scene, scene_id))
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()
        assert db.get(ScreenplayEntry, entry_id) is not None


def test_create_all_leaves_existing_project_chapter_scene_and_character_records_intact():
    with SessionLocal() as db:
        project, chapter, scene, character = create_scene_and_character(
            db, "Existing screenplay foundation records"
        )
        project_id, chapter_id, scene_id, character_id = (
            project.id,
            chapter.id,
            scene.id,
            character.id,
        )
        db.commit()

    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        saved_project = db.get(Project, project_id)
        saved_chapter = db.get(Chapter, chapter_id)
        saved_scene = db.get(Scene, scene_id)
        saved_character = db.get(Character, character_id)
        assert (saved_project.name, saved_project.description) == (
            "Existing screenplay foundation records",
            "",
        )
        assert (saved_chapter.project_id, saved_chapter.title, saved_chapter.position) == (
            project_id,
            "Episode",
            1,
        )
        assert (saved_scene.chapter_id, saved_scene.title, saved_scene.position) == (
            chapter_id,
            "Interior",
            1,
        )
        assert (saved_character.project_id, saved_character.name) == (project_id, "Speaker")
