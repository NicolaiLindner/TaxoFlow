"""Application settings from environment variables"""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings"""
    # Database
    db_server: str
    db_database: str
    db_user: str
    db_password: str
    db_driver: str = "ODBC Driver 17 for SQL Server"
    db_trusted_connection: bool = False
    
    # OpenAI
    openai_api_key: str
    openai_org_id: Optional[str] = None
    
    # Default Models
    default_embedding_model: str = "text-embedding-3-small"
    default_embedding_dims: int = 1536
    default_llm_fast: str = "gpt-4o-mini"
    default_llm_deep: str = "gpt-4o"
    
    # Default Config
    default_retrieval_k: int = 8
    default_retrieval_min_similarity: float = 0.65
    default_prompt_version: str = "v1"
    default_max_depth: int = 50
    
    # Escalation
    escalation_enabled: bool = True
    escalation_confidence_threshold: float = 0.70
    escalation_ambiguity_margin: float = 0.05
    escalation_min_children_for_deep: int = 8
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()
