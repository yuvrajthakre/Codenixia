import os
from dataclasses import dataclass

def _secret(name, default=""):
    value = os.getenv(name)
    if value is not None:
        return value
    # Streamlit Community Cloud secrets fallback.
    try:
        import streamlit as st
        return str(st.secrets.get(name, default))
    except Exception:
        return default


def _smtp_port() -> int:
    try:
        return int(_secret("SMTP_PORT", "587"))
    except (TypeError, ValueError):
        return 587

@dataclass(frozen=True)
class Settings:
    llm_provider: str = _secret("LLM_PROVIDER", "gemini").lower()
    embedding_provider: str = _secret("EMBEDDING_PROVIDER", "gemini").lower()
    gemini_api_key: str = _secret("GEMINI_API_KEY")
    gemini_model: str = _secret("GEMINI_MODEL", "gemini-2.5-flash")
    gemini_embedding_model: str = _secret("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001")
    openai_api_key: str = _secret("OPENAI_API_KEY")
    openai_model: str = _secret("OPENAI_MODEL", "gpt-4o-mini")
    openai_embedding_model: str = _secret("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
    database_url: str = _secret("DATABASE_URL", "sqlite:///./business_assistant.db")
    knowledge_data_dir: str = _secret("KNOWLEDGE_DATA_DIR", "data")
    admin_password: str = _secret("ADMIN_PASSWORD")
    smtp_host: str = _secret("SMTP_HOST")
    smtp_port: int = _smtp_port()
    smtp_username: str = _secret("SMTP_USERNAME")
    smtp_password: str = _secret("SMTP_PASSWORD")
    notification_email: str = _secret("NOTIFICATION_EMAIL")
    sender_email: str = _secret("SENDER_EMAIL")

settings = Settings()
