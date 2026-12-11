from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    anthropic_api_key: str = ""
    claude_model: str = "claude-sonnet-5"
    sitemap_url: str = "https://support.brilliantdirectories.com/support/sitemap.xml"
    data_dir: str = "data"
    chroma_dir: str = "data/chroma"
    state_file: str = "data/crawl_state.json"
    sqlite_path: str = "data/brain.sqlite3"
    crawl_concurrency: int = 2
    crawl_delay_seconds: float = 1.0
    confidence_threshold: float = 0.55
    top_k: int = 5
    refresh_cron_hour: int = 3  # 3am daily


settings = Settings()
