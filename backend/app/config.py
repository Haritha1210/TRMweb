from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    app_name: str = "WiseRecruitment"
    app_env: str = "development"
    debug: bool = True

    database_url: str = "sqlite:///./trms_local.db"
    redis_url: str = "redis://localhost:6379/0"

    secret_key: str = "change-me-in-production"
    access_token_expire_minutes: int = 480
    algorithm: str = "HS256"

    elasticsearch_url: str = "http://localhost:9200"
    elasticsearch_index: str = "candidates"

    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    aws_s3_bucket: str = "wiserecruitment-resumes"
    aws_region: str = "us-east-1"

    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    brevo_api_key: str = ""
    brevo_sender_email: str = "noreply@wiserecruitment.com"
    brevo_sender_name: str = "WiseRecruitment"

    cors_origins: str = "http://localhost:3000"
    max_upload_size_mb: int = 10
    allowed_extensions: str = ".pdf,.doc,.docx,.jpg,.jpeg,.png"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",")]

    @property
    def allowed_extensions_list(self) -> list[str]:
        return [e.strip().lower() for e in self.allowed_extensions.split(",")]

    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache
def get_settings() -> Settings:
    return Settings()
