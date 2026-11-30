from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration. Secrets are read here and never sent to the browser."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    muse_mode: str = "demo"
    muse_spend_limit_usd: float = 25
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
    database_url: str = ""
    redis_url: str = ""

    @property
    def mode(self) -> str:
        value = self.muse_mode.strip().lower()
        if value == "live":
            return "live"
        return "demo"


def get_settings() -> Settings:
    return Settings()
