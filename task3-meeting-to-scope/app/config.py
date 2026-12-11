from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    anthropic_api_key: str = ""
    claude_model: str = "claude-sonnet-5"
    knowledge_brain_url: str = "http://localhost:8000"
    output_dir: str = "output"
    hourly_rate_usd: float = 100.0


settings = Settings()
