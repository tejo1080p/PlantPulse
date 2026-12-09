"""All configuration comes from environment variables (or a local .env file)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "PlantPulse"
    app_env: str = "local"
    github_url: str = "https://github.com/tejo1080p/PlantPulse"
    guide_url: str = "https://github.com/tejo1080p/PlantPulse/blob/main/GUIDE.md"

    database_url: str = "sqlite:///./local.db"
    db_hostaddr: str | None = None  # local-only DNS workaround (libpq hostaddr)

    storage_secret: str = "change-me-in-production"
    cors_origins: list[str] = []

    # Live replay of held-out rows onto the simulated plant
    replay_enabled: bool = True
    replay_interval_s: float = 6.0
    replay_stress_fraction: float = 0.1  # share of ticks that draw a real failure row so the demo is not all green
    amber_ratio: float = 0.5  # amber when risk >= amber_ratio * decision threshold


@lru_cache
def get_settings() -> Settings:
    return Settings()
