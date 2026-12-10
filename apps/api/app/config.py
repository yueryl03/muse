from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

_API_ROOT = Path(__file__).resolve().parents[1]
_REPO_ROOT = _API_ROOT.parents[1]
_ENV_FILES = tuple(
    str(path)
    for path in (_REPO_ROOT / ".env", _API_ROOT / ".env")
    if path.is_file()
)


class Settings(BaseSettings):
    """Runtime configuration. Secrets are read here and never sent to the browser."""

    model_config = SettingsConfigDict(
        env_file=_ENV_FILES,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    muse_mode: str = "demo"
    muse_spend_limit_usd: float = 25
    muse_rate_limit_per_minute: int = 30
    ark_base_url: str = "https://ark.ap-southeast.bytepluses.com/api/v3"
    ark_api_key: str = ""
    seedream_model_id: str = ""
    seedance_model_id: str = ""
    bfl_api_key: str = ""
    flux_model_path: str = "/v1/flux-2-pro"
    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = ""
    llm_vision_model: str = ""
    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_image_model: str = "bytedance-seed/seedream-5-5"
    openrouter_layer_api_key: str = ""
    gemini_api_key: str = ""
    database_url: str = ""
    redis_url: str = ""
    storage_dir: str = "storage"
    muse_max_upload_bytes: int = 8_000_000
    muse_seed_samples: bool = True
    muse_auto_generate: bool = True

    @property
    def mode(self) -> str:
        value = self.muse_mode.strip().lower()
        if value == "live":
            return "live"
        return "demo"


def get_settings() -> Settings:
    return Settings()
