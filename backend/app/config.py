from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    # AWS Bedrock
    AWS_ACCESS_KEY_ID: str
    AWS_SECRET_ACCESS_KEY: str
    AWS_REGION: str = "us-east-1"
    BEDROCK_MODEL_SONNET: str = "us.anthropic.claude-sonnet-4-5-20250929-v1:0"
    BEDROCK_MODEL_HAIKU: str = "us.anthropic.claude-haiku-4-5-20251001-v1:0"
    BEDROCK_MODEL_OPUS: str = "us.anthropic.claude-opus-4-6-v1"

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://abhis_m3@localhost:5432/marketing_intelligence"
    DATABASE_URL_SYNC: str = "postgresql://abhis_m3@localhost:5432/marketing_intelligence"

    # ChromaDB
    CHROMA_PERSIST_DIR: str = str(Path(__file__).parent.parent.parent / "chroma_db")

    # n8n
    N8N_BASE_URL: str = "http://localhost:5678"
    N8N_API_KEY: str = ""
    N8N_WEBHOOK_URL: str = "http://localhost:5678/webhook/marketing-action"

    model_config = {"env_file": str(Path(__file__).parent.parent.parent / ".env")}


settings = Settings()
