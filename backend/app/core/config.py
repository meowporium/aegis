"""
AEGIS Core Configuration
-------------------------
Single source of truth for all environment-driven settings.
Every service (Postgres, Neo4j, Qdrant, Redis, Ollama) is configured here
so agents and services never read os.environ directly.
"""
from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- App ---
    APP_NAME: str = "AEGIS"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"
    CORS_ORIGINS: List[str] = ["http://localhost:3000"]

    # --- Postgres (system of record: events, alerts, hosts, users, reports) ---
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "aegis"
    POSTGRES_USER: str = "aegis"
    POSTGRES_PASSWORD: str = "aegis_dev_password"

    @property
    def DATABASE_URL(self) -> str:
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @property
    def DATABASE_URL_SYNC(self) -> str:
        # used by Alembic migrations
        return (
            f"postgresql+psycopg2://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    # --- Neo4j (attack graph: entities + relationships + attack paths) ---
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "aegis_dev_password"

    # --- Qdrant (vector store for Athena's RAG: MITRE/CVE/NIST/CERT) ---
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333
    QDRANT_COLLECTION_THREAT_INTEL: str = "aegis_threat_intel"

    # --- Redis (pub/sub for live event streaming + task queue + cache) ---
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0

    @property
    def REDIS_URL(self) -> str:
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"

    # --- Ollama (local LLM inference for all agents) ---
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.1:8b"
    OLLAMA_EMBEDDING_MODEL: str = "nomic-embed-text"

    # --- Sentence Transformers (fallback / secondary embedder) ---
    SENTENCE_TRANSFORMER_MODEL: str = "all-MiniLM-L6-v2"

    # --- Anomaly detection ---
    ISOLATION_FOREST_CONTAMINATION: float = 0.02
    ANOMALY_SCORE_THRESHOLD: float = 0.65

    # --- Redis channel names (contract shared by Sentinel -> WS -> Frontend) ---
    CHANNEL_RAW_EVENTS: str = "aegis:events:raw"
    CHANNEL_ANOMALIES: str = "aegis:events:anomalies"
    CHANNEL_THREATS: str = "aegis:events:threats"
    CHANNEL_AGENT_STATUS: str = "aegis:agents:status"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
