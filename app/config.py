from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    groq_api_key: SecretStr
    tavily_api_key: SecretStr

    supabase_url: str
    supabase_publishable_key: SecretStr
    supabase_db_url: SecretStr

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings() # pyright: ignore[reportCallIssue]