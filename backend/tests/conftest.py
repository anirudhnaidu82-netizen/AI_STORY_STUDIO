import os
import sys
import tempfile
from pathlib import Path


_database_directory = tempfile.TemporaryDirectory(prefix="ai-story-studio-pytest-")
_database_path = Path(_database_directory.name) / "test.sqlite3"
_environment_key = "AI_STORY_STUDIO_DATABASE_URL"
_previous_database_url = os.environ.get(_environment_key)
os.environ[_environment_key] = f"sqlite:///{_database_path.as_posix()}"


def pytest_unconfigure(config):
    database_module = sys.modules.get("app.core.database")
    if database_module is not None:
        database_module.engine.dispose()

    _database_directory.cleanup()
    if _previous_database_url is None:
        os.environ.pop(_environment_key, None)
    else:
        os.environ[_environment_key] = _previous_database_url