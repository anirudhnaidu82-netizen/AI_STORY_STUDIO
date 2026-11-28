from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[3]
WORKSPACE_DIR = PROJECT_ROOT / "workspace"
WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)


class Settings(BaseSettings):
    app_name: str = "AI Story Studio"
    database_url: str = f"sqlite:///{(WORKSPACE_DIR / 'ai_story_studio.db').as_posix()}"

    model_config = SettingsConfigDict(env_prefix="AI_STORY_STUDIO_")


settings = Settings()
