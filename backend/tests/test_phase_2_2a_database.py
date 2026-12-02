import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

from app.core.database import Base, SessionLocal, engine
from app.main import app  # noqa: F401 - imports all models before metadata inspection
from app.models.chapter import Chapter
from app.models.character import Character
from app.models.outline_beat import OutlineBeat
from app.models.project import Project
from app.models.scene import Scene


def test_new_phase_2_2a_tables_are_created():
    table_names = set(inspect(engine).get_table_names())
    assert {"characters", "outline_beats", "scenes", "scene_characters"} <= table_names
    assert {"projects", "chapters"} <= table_names


def test_create_all_preserves_existing_project_and_chapter_rows():
    with SessionLocal() as db:
        project = Project(name="Existing project", description="Keep this")
        db.add(project)
        db.flush()
        chapter = Chapter(
            project_id=project.id,
            title="Existing episode",
            content="Existing chapter text",
            position=4,
        )
        db.add(chapter)
        db.commit()
        project_id, chapter_id = project.id, chapter.id

    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        saved_project = db.get(Project, project_id)
        saved_chapter = db.get(Chapter, chapter_id)
        assert (saved_project.name, saved_project.description) == (
            "Existing project",
            "Keep this",
        )
        assert (
            saved_chapter.project_id,
            saved_chapter.title,
            saved_chapter.content,
            saved_chapter.position,
        ) == (project_id, "Existing episode", "Existing chapter text", 4)


def test_models_relate_project_chapter_beats_scenes_and_reusable_characters():
    with SessionLocal() as db:
        project = Project(name="Foundation test", description="")
        db.add(project)
        db.flush()
        chapter = Chapter(project_id=project.id, title="Episode 1", content="", position=1)
        character = Character(project_id=project.id, name="Meera")
        db.add_all([chapter, character])
        db.flush()

        beat = OutlineBeat(chapter_id=chapter.id, position=1, title="Inciting event")
        db.add(beat)
        db.flush()
        scene = Scene(
            chapter_id=chapter.id,
            outline_beat_id=beat.id,
            position=1,
            title="Village square",
        )
        scene.characters.append(character)
        db.add(scene)
        db.commit()

        db.expire_all()
        saved_scene = db.get(Scene, scene.id)
        assert saved_scene.chapter.project_id == project.id
        assert saved_scene.outline_beat.title == "Inciting event"
        assert [item.name for item in saved_scene.characters] == ["Meera"]
        assert saved_scene.characters[0].project_id == project.id


def test_character_reuse_across_project_chapters_is_allowed():
    with SessionLocal() as db:
        project = Project(name="Reusable character test", description="")
        db.add(project)
        db.flush()
        first_chapter = Chapter(
            project_id=project.id, title="Episode 1", content="", position=1
        )
        second_chapter = Chapter(
            project_id=project.id, title="Episode 2", content="", position=2
        )
        character = Character(project_id=project.id, name="Meera")
        db.add_all([first_chapter, second_chapter, character])
        db.flush()
        first_scene = Scene(chapter_id=first_chapter.id, position=1, title="First scene")
        second_scene = Scene(chapter_id=second_chapter.id, position=1, title="Next episode")
        first_scene.characters.append(character)
        second_scene.characters.append(character)
        db.add_all([first_scene, second_scene])
        db.commit()

        db.expire_all()
        saved_character = db.get(Character, character.id)
        assert len(saved_character.scenes) == 2


def test_database_rejects_cross_project_characters_and_cross_chapter_beats():
    with SessionLocal() as db:
        first_project = Project(name="First owner", description="")
        second_project = Project(name="Second owner", description="")
        db.add_all([first_project, second_project])
        db.flush()
        first_chapter = Chapter(
            project_id=first_project.id, title="Episode A", content="", position=1
        )
        second_chapter = Chapter(
            project_id=second_project.id, title="Episode B", content="", position=1
        )
        first_character = Character(project_id=first_project.id, name="A")
        second_character = Character(project_id=second_project.id, name="B")
        db.add_all([first_chapter, second_chapter, first_character, second_character])
        db.flush()
        second_beat = OutlineBeat(
            chapter_id=second_chapter.id, position=1, title="Other episode beat"
        )
        db.add(second_beat)
        db.commit()

        wrong_beat_scene = Scene(
            chapter_id=first_chapter.id,
            outline_beat_id=second_beat.id,
            position=1,
            title="Wrong beat owner",
        )
        db.add(wrong_beat_scene)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()

        valid_scene = Scene(
            chapter_id=first_chapter.id, position=1, title="Valid scene"
        )
        valid_scene.characters.append(second_character)
        db.add(valid_scene)
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()

        valid_scene = Scene(
            chapter_id=first_chapter.id, position=1, title="Valid scene"
        )
        valid_scene.characters.append(first_character)
        db.add(valid_scene)
        db.commit()


def test_new_foreign_keys_reject_missing_owners_and_relationship_targets():
    with SessionLocal() as db:
        db.add(Character(project_id=999999, name="Orphan"))
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()

        db.add(OutlineBeat(chapter_id=999999, position=1, title="Orphan beat"))
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()

        db.add(Scene(chapter_id=999999, position=1, title="Orphan scene"))
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()
