from dataclasses import dataclass
import os
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlsplit
from dotenv import load_dotenv
from pgvector.psycopg import register_vector
from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine, URL

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

DEFAULT_EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
DEFAULT_EMBEDDING_DIM = 384
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash"
LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1", "::1", ""})

_SHARED_ENGINE: Engine | None = None


@dataclass(frozen=True)
class DbConfig:
    host: str
    port: int
    database: str
    user: str
    password: str
    sslmode: str = "prefer"
    channel_binding: str = ""


@dataclass(frozen=True)
class EmbeddingConfig:
    model_name: str
    embedding_dim: int


@dataclass(frozen=True)
class GeminiConfig:
    api_key: str
    model_name: str


def get_config_value(key: str, default: str = "") -> str:
    env_val = os.getenv(key)
    if env_val is not None and str(env_val).strip() != "":
        return str(env_val).strip()
    try:
        import streamlit as st

        secret_val = st.secrets.get(key)
        if secret_val is not None and str(secret_val).strip() != "":
            return str(secret_val).strip()
    except Exception:
        pass
    return default


def resolve_default_sslmode(host: str, explicit_sslmode: str | None = None) -> str:
    cleaned_explicit = str(explicit_sslmode or "").strip()
    if cleaned_explicit:
        return cleaned_explicit
    cleaned_host = str(host or "").strip().lower()
    return "prefer" if cleaned_host in LOCAL_HOSTS else "require"


def get_db_config() -> DbConfig:
    raw_url = get_config_value("DATABASE_URL", "")
    explicit_ssl = get_config_value("DB_SSLMODE", "")
    explicit_cb = get_config_value("DB_CHANNEL_BINDING", "")

    if raw_url:
        parsed = urlsplit(raw_url)
        query_params = parse_qs(parsed.query)
        host = parsed.hostname or "localhost"
        port = int(parsed.port or 5432)
        database = unquote(parsed.path.lstrip("/")) or "tourism"
        user = unquote(parsed.username or "postgres")
        password = unquote(parsed.password or "")
        url_ssl = query_params.get("sslmode", [""])[0]
        url_cb = query_params.get("channel_binding", [""])[0]
        sslmode = resolve_default_sslmode(host, explicit_ssl or url_ssl)
        channel_binding = (explicit_cb or url_cb).strip()
        return DbConfig(
            host=host,
            port=port,
            database=database,
            user=user,
            password=password,
            sslmode=sslmode,
            channel_binding=channel_binding,
        )

    host = get_config_value("DB_HOST", "localhost")
    port = int(get_config_value("DB_PORT", "5432"))
    database = get_config_value("DB_NAME", "tourism")
    user = get_config_value("DB_USER", "postgres")
    password = get_config_value("DB_PASSWORD", "")
    sslmode = resolve_default_sslmode(host, explicit_ssl)
    return DbConfig(
        host=host,
        port=port,
        database=database,
        user=user,
        password=password,
        sslmode=sslmode,
        channel_binding=explicit_cb,
    )


def get_embedding_config() -> EmbeddingConfig:
    model_name = get_config_value("EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL)
    dim_raw = get_config_value("EMBEDDING_DIM", str(DEFAULT_EMBEDDING_DIM))
    return EmbeddingConfig(
        model_name=model_name,
        embedding_dim=int(dim_raw),
    )


def get_gemini_config() -> GeminiConfig:
    api_key = get_config_value("GEMINI_API_KEY", "")
    model_name = get_config_value("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)
    return GeminiConfig(
        api_key=api_key,
        model_name=model_name,
    )


def get_admin_sync_passcode() -> str:
    return get_config_value("ADMIN_SYNC_PASSCODE", "")


def get_engine(config: DbConfig | None = None) -> Engine:
    cfg = config if config is not None else get_db_config()
    database_url = URL.create(
        drivername="postgresql+psycopg",
        username=cfg.user,
        password=cfg.password,
        host=cfg.host,
        port=cfg.port,
        database=cfg.database,
    )

    connect_args: dict[str, Any] = {"connect_timeout": 15}
    if cfg.sslmode:
        connect_args["sslmode"] = cfg.sslmode
    if cfg.channel_binding:
        connect_args["channel_binding"] = cfg.channel_binding
    if "-pooler." in cfg.host.lower():
        connect_args["prepare_threshold"] = None

    engine = create_engine(
        database_url,
        pool_pre_ping=True,
        pool_recycle=300,
        connect_args=connect_args,
    )

    @event.listens_for(engine, "connect")
    def _register_pgvector(dbapi_connection, _connection_record) -> None:
        try:
            register_vector(dbapi_connection)
        except Exception:
            try:
                dbapi_connection.rollback()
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
    cfg = get_db_config()
    engine = get_engine(cfg)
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
    print(f"0. Host / SSLMode -> {cfg.host}:{cfg.port} (sslmode={cfg.sslmode})")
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
