from dataclasses import dataclass
import os
from pathlib import Path
from dotenv import load_dotenv
from pgvector.psycopg import register_vector
from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine, URL

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

DEFAULT_EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
DEFAULT_EMBEDDING_DIM = 384
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash"

_SHARED_ENGINE: Engine | None = None


@dataclass(frozen=True)
class DbConfig:
    host: str
    port: int
    database: str
    user: str
    password: str


@dataclass(frozen=True)
class EmbeddingConfig:
    model_name: str
    embedding_dim: int


@dataclass(frozen=True)
class GeminiConfig:
    api_key: str
    model_name: str


def get_db_config() -> DbConfig:
    return DbConfig(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME", "tourism"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", ""),
    )


def get_embedding_config() -> EmbeddingConfig:
    model_name = (os.getenv("EMBEDDING_MODEL") or DEFAULT_EMBEDDING_MODEL).strip()
    dim_raw = (os.getenv("EMBEDDING_DIM") or str(DEFAULT_EMBEDDING_DIM)).strip()
    return EmbeddingConfig(
        model_name=model_name,
        embedding_dim=int(dim_raw),
    )


def get_gemini_config() -> GeminiConfig:
    api_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    model_name = (os.getenv("GEMINI_MODEL") or DEFAULT_GEMINI_MODEL).strip()
    return GeminiConfig(
        api_key=api_key,
        model_name=model_name,
    )


def get_engine() -> Engine:
    cfg = get_db_config()
    database_url = URL.create(
        drivername="postgresql+psycopg",
        username=cfg.user,
        password=cfg.password,
        host=cfg.host,
        port=cfg.port,
        database=cfg.database,
    )
    engine = create_engine(
        database_url,
        pool_pre_ping=True,
        connect_args={"connect_timeout": 5},
    )

    @event.listens_for(engine, "connect")
    def _register_pgvector(dbapi_connection, _connection_record) -> None:
        try:
            register_vector(dbapi_connection)
        except Exception:
            pass

    return engine


def get_shared_engine() -> Engine:
    global _SHARED_ENGINE
    if _SHARED_ENGINE is None:
        _SHARED_ENGINE = get_engine()
    return _SHARED_ENGINE


def dispose_shared_engine() -> None:
    global _SHARED_ENGINE
    if _SHARED_ENGINE is not None:
        _SHARED_ENGINE.dispose()
        _SHARED_ENGINE = None


def test_connection() -> None:
    engine = get_engine()
    try:
        with engine.connect() as conn:
            current_db = conn.execute(text("SELECT current_database();")).scalar_one()
            pg_version = conn.execute(text("SELECT version();")).scalar_one()
            vector_ext = conn.execute(
                text("SELECT extname, extversion FROM pg_extension WHERE extname = 'vector';")
            ).fetchone()
    finally:
        engine.dispose()

    print("=== Database Connection Test ===")
    print(f"1. SELECT current_database(); -> {current_db}")
    print(f"2. SELECT version(); -> {pg_version}")
    if vector_ext:
        print(
            "3. SELECT extname, extversion FROM pg_extension WHERE extname = 'vector'; "
            f"-> extname={vector_ext[0]}, extversion={vector_ext[1]} (pgvector 已成功啟用)"
        )
    else:
        print(
            "3. SELECT extname, extversion FROM pg_extension WHERE extname = 'vector'; "
            "-> (無資料，pgvector 尚未啟用)"
        )


if __name__ == "__main__":
    test_connection()
