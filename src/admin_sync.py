from collections.abc import Callable
from dataclasses import dataclass
import hmac
from pathlib import Path
import time
from typing import Any
import requests
from sentence_transformers import SentenceTransformer
from sqlalchemy import text
from sqlalchemy.engine import Engine

from src.clean_attractions import PROCESSED_OUTPUT_PATH, transform_attractions_records
from src.create_bi_views import BI_VIEW_NAME, create_bi_view
from src.db import get_admin_sync_passcode, get_embedding_config, get_shared_engine
from src.embed_attractions import (
    HNSW_INDEX_NAME,
    embed_pending_attractions,
    ensure_embedding_column,
    ensure_hnsw_index,
)
from src.get_attractions import (
    RAW_OUTPUT_PATH,
    fetch_all_attractions,
    get_access_token,
    save_raw_json,
)
from src.load_to_db import (
    CREATE_TABLE_SQL,
    dataframe_to_db_records,
    upsert_attractions_records,
)
from src.query_logger import (
    QUERY_LOGS_BI_VIEW,
    QUERY_LOGS_TABLE,
    build_query_logs_table_ddl,
    build_query_logs_view_ddl,
)
from src.semantic_search import get_cached_embedding_model

ACTION_EXISTING = "已存在"
ACTION_CREATED = "本次新建"


@dataclass(frozen=True)
class DatabaseReadiness:
    reachable: bool
    has_attractions_table: bool
    attractions_count: int
    embedded_count: int
    is_ready: bool
    error_detail: str | None = None


@dataclass(frozen=True)
class SchemaObjectStatus:
    object_type: str
    object_name: str
    action: str


@dataclass(frozen=True)
class SyncSummary:
    extension_action: str
    schema_objects: list[SchemaObjectStatus]
    downloaded_count: int
    cleaned_count: int
    upserted_count: int
    newly_embedded_count: int
    total_in_db: int
    elapsed_seconds: float


def verify_admin_passcode(
    input_passcode: str | None,
    configured_passcode: str | None = None,
) -> bool:
    expected = (
        str(configured_passcode).strip()
        if configured_passcode is not None
        else get_admin_sync_passcode()
    )
    candidate = str(input_passcode or "").strip()
    if not expected or not candidate:
        return False
    return hmac.compare_digest(expected.encode("utf-8"), candidate.encode("utf-8"))


def check_database_readiness(engine: Engine | None = None) -> DatabaseReadiness:
    target_engine = engine if engine is not None else get_shared_engine()
    try:
        with target_engine.connect() as conn:
            has_table = bool(
                conn.execute(
                    text("SELECT to_regclass('public.attractions') IS NOT NULL;")
                ).scalar_one()
            )
            if not has_table:
                return DatabaseReadiness(
                    reachable=True,
                    has_attractions_table=False,
                    attractions_count=0,
                    embedded_count=0,
                    is_ready=False,
                    error_detail=None,
                )

            has_emb_col = bool(
                conn.execute(
                    text(
                        """
                        SELECT EXISTS (
                            SELECT 1
                            FROM information_schema.columns
                            WHERE table_schema = 'public'
                              AND table_name = 'attractions'
                              AND column_name = 'embedding'
                        );
                        """
                    )
                ).scalar_one()
            )
            if has_emb_col:
                row = conn.execute(
                    text("SELECT COUNT(*), COUNT(embedding) FROM public.attractions;")
                ).fetchone()
                total_cnt = int(row[0]) if row else 0
                emb_cnt = int(row[1]) if row else 0
            else:
                total_cnt = int(
                    conn.execute(text("SELECT COUNT(*) FROM public.attractions;")).scalar_one()
                )
                emb_cnt = 0

            return DatabaseReadiness(
                reachable=True,
                has_attractions_table=True,
                attractions_count=total_cnt,
                embedded_count=emb_cnt,
                is_ready=total_cnt > 0 and emb_cnt > 0,
                error_detail=None,
            )
    except Exception as exc:
        detail = f"[{type(exc).__name__}] {str(exc).strip() or repr(exc)}"
        return DatabaseReadiness(
            reachable=False,
            has_attractions_table=False,
            attractions_count=0,
            embedded_count=0,
            is_ready=False,
            error_detail=detail,
        )


def ensure_vector_extension(engine: Engine) -> str:
    with engine.begin() as conn:
        existed = bool(
            conn.execute(
                text("SELECT EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'vector');")
            ).scalar_one()
        )
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))
    return ACTION_EXISTING if existed else ACTION_CREATED


def _regclass_exists(conn: Any, qualified_name: str) -> bool:
    return bool(
        conn.execute(
            text("SELECT to_regclass(:qname) IS NOT NULL;"),
            {"qname": qualified_name},
        ).scalar_one()
    )


def _column_exists(conn: Any, table_name: str, column_name: str) -> bool:
    return bool(
        conn.execute(
            text(
                """
                SELECT EXISTS (
                    SELECT 1
                    FROM information_schema.columns
                    WHERE table_schema = 'public'
                      AND table_name = :tname
                      AND column_name = :cname
                );
                """
            ),
            {"tname": table_name, "cname": column_name},
        ).scalar_one()
    )


def inspect_and_ensure_schema_objects(
    engine: Engine,
    embedding_dim: int,
    progress_callback: Callable[[SchemaObjectStatus], None] | None = None,
) -> list[SchemaObjectStatus]:
    statuses: list[SchemaObjectStatus] = []

    def record(obj_type: str, obj_name: str, existed: bool) -> None:
        item = SchemaObjectStatus(
            object_type=obj_type,
            object_name=obj_name,
            action=ACTION_EXISTING if existed else ACTION_CREATED,
        )
        statuses.append(item)
        if progress_callback:
            progress_callback(item)

    with engine.begin() as conn:
        attr_existed = _regclass_exists(conn, "public.attractions")
        conn.execute(text(CREATE_TABLE_SQL))
    record("資料表", "public.attractions", attr_existed)

    with engine.connect() as conn:
        emb_col_existed = _column_exists(conn, "attractions", "embedding")
    ensure_embedding_column(engine, expected_dim=embedding_dim)
    record("向量欄位", "public.attractions.embedding", emb_col_existed)

    with engine.begin() as conn:
        city_idx_existed = _regclass_exists(conn, "public.idx_attractions_city")
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_attractions_city ON attractions (city);"))
    record("索引", "public.idx_attractions_city", city_idx_existed)

    q_table_sql, q_time_idx_sql, q_status_idx_sql = build_query_logs_table_ddl()
    with engine.begin() as conn:
        qlogs_existed = _regclass_exists(conn, f"public.{QUERY_LOGS_TABLE}")
        conn.execute(text(q_table_sql))
    record("資料表", f"public.{QUERY_LOGS_TABLE}", qlogs_existed)

    with engine.begin() as conn:
        q_time_existed = _regclass_exists(conn, "public.idx_query_logs_created_at")
        conn.execute(text(q_time_idx_sql))
    record("索引", "public.idx_query_logs_created_at", q_time_existed)

    with engine.begin() as conn:
        q_status_existed = _regclass_exists(conn, "public.idx_query_logs_status")
        conn.execute(text(q_status_idx_sql))
    record("索引", "public.idx_query_logs_status", q_status_existed)

    with engine.connect() as conn:
        v1_existed = _regclass_exists(conn, f"public.{BI_VIEW_NAME}")
    create_bi_view(engine)
    record("檢視表", f"public.{BI_VIEW_NAME}", v1_existed)

    q_drop_view_sql, q_create_view_sql = build_query_logs_view_ddl()
    with engine.begin() as conn:
        v2_existed = _regclass_exists(conn, f"public.{QUERY_LOGS_BI_VIEW}")
        conn.execute(text(q_drop_view_sql))
        conn.execute(text(q_create_view_sql))
    record("檢視表", f"public.{QUERY_LOGS_BI_VIEW}", v2_existed)

    with engine.connect() as conn:
        hnsw_existed = _regclass_exists(conn, f"public.{HNSW_INDEX_NAME}")
    ensure_hnsw_index(engine)
    record("向量索引", f"public.{HNSW_INDEX_NAME}", hnsw_existed)

    return statuses


def run_full_sync_pipeline(
    engine: Engine | None = None,
    model: SentenceTransformer | None = None,
    raw_json_path: Path = RAW_OUTPUT_PATH,
    clean_csv_path: Path = PROCESSED_OUTPUT_PATH,
    log_callback: Callable[[str], None] | None = None,
    progress_callback: Callable[[float, str], None] | None = None,
) -> SyncSummary:
    start_ts = time.perf_counter()
    target_engine = engine if engine is not None else get_shared_engine()
    emb_cfg = get_embedding_config()

    def emit_log(msg: str) -> None:
        if log_callback:
            log_callback(msg)

    def emit_progress(ratio: float, label: str) -> None:
        if progress_callback:
            clamped = max(0.0, min(1.0, float(ratio)))
            progress_callback(clamped, label)

    emit_progress(0.03, "階段 (1/4)：檢查本機目錄與 PostgreSQL pgvector 擴充套件...")
    raw_json_path.parent.mkdir(parents=True, exist_ok=True)
    clean_csv_path.parent.mkdir(parents=True, exist_ok=True)

    ext_action = ensure_vector_extension(target_engine)
    target_engine.dispose()
    emit_log(f"階段 (1/4) 完成：資料目錄已就緒，擴充套件 vector [{ext_action}]（連線池已重新綁定向量型別）")

    emit_progress(0.10, "階段 (2/4)：檢查並自動建立所有資料表、檢視表與索引...")
    schema_statuses = inspect_and_ensure_schema_objects(
        engine=target_engine,
        embedding_dim=emb_cfg.embedding_dim,
        progress_callback=lambda st_item: emit_log(
            f"  - {st_item.object_type} `{st_item.object_name}`：**{st_item.action}**"
        ),
    )

    emit_progress(0.18, "階段 (3/4)：向 TDX API 分頁下載全台最新觀光景點資料...")
    with requests.Session() as session:
        token = get_access_token(session)
        raw_records = fetch_all_attractions(
            session=session,
            access_token=token,
            progress_callback=lambda msg: emit_log(f"  - {msg}"),
        )
    downloaded_count = len(raw_records)
    save_raw_json(raw_records, raw_json_path)

    emit_progress(0.45, "階段 (3/4)：執行欄位展平、文字清洗與座標範圍檢核...")
    clean_df = transform_attractions_records(raw_records, output_csv_path=clean_csv_path)
    cleaned_count = len(clean_df)
    db_records = dataframe_to_db_records(clean_df)

    emit_progress(0.50, f"階段 (3/4)：批次冪等 Upsert {cleaned_count:,} 筆景點至 PostgreSQL...")
    upserted_count = upsert_attractions_records(
        engine=target_engine,
        records=db_records,
        ensure_table=False,
        progress_callback=lambda done, total: emit_progress(
            0.50 + 0.12 * (done / max(total, 1)),
            f"階段 (3/4)：已寫入 {done:,} / {total:,} 筆景點資料...",
        ),
    )
    emit_log(
        f"階段 (3/4) 完成：TDX 下載 {downloaded_count:,} 筆 -> 清洗後 {cleaned_count:,} 筆 -> 入庫 {upserted_count:,} 筆"
    )

    emit_progress(0.64, "階段 (4/4)：載入多語系向量模型並針對待處理景點執行 384 維向量化...")
    active_model = model if model is not None else get_cached_embedding_model()
    actual_dim = active_model.get_embedding_dimension()
    if actual_dim != emb_cfg.embedding_dim:
        raise ValueError(
            f"模型輸出維度 ({actual_dim}) 與設定 EMBEDDING_DIM ({emb_cfg.embedding_dim}) 不一致。"
        )

    newly_embedded = embed_pending_attractions(
        engine=target_engine,
        model=active_model,
        log_progress=True,
        progress_callback=lambda done, total: emit_progress(
            0.65 + 0.30 * (done / max(total, 1)),
            f"階段 (4/4)：已完成 {done:,} / {total:,} 筆 384 維語意向量編碼...",
        ),
    )
    emit_progress(0.97, "階段 (4/4)：確認 HNSW 餘弦相似度向量索引就緒...")
    ensure_hnsw_index(target_engine)

    with target_engine.connect() as conn:
        total_in_db = int(
            conn.execute(text("SELECT COUNT(*) FROM public.attractions;")).scalar_one()
        )

    elapsed_sec = round(time.perf_counter() - start_ts, 2)
    emit_log(
        f"階段 (4/4) 完成：本次新增向量化 {newly_embedded:,} 筆，資料庫總筆數 {total_in_db:,} 筆，HNSW 索引已就緒"
    )
    emit_progress(1.0, "全部同步與建置流程已完成！")

    return SyncSummary(
        extension_action=ext_action,
        schema_objects=schema_statuses,
        downloaded_count=downloaded_count,
        cleaned_count=cleaned_count,
        upserted_count=upserted_count,
        newly_embedded_count=newly_embedded,
        total_in_db=total_in_db,
        elapsed_seconds=elapsed_sec,
    )
