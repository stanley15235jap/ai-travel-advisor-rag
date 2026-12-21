from pathlib import Path
import sys
from typing import Any
from sqlalchemy import text
from sqlalchemy.engine import Connection, Engine

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.db import dispose_shared_engine, get_db_config, get_shared_engine
from src.semantic_search import normalize_city

QUERY_LOGS_TABLE = "query_logs"
QUERY_LOGS_BI_VIEW = "vw_query_logs_bi"
ALL_CITIES_LABEL = "不限縣市"
VALID_STATUSES: tuple[str, ...] = ("success", "error", "empty")
QUERY_THEME_CATEGORIES: tuple[str, ...] = (
    "長輩/無障礙",
    "親子/家庭",
    "溫泉/泡湯",
    "夜景/夕陽",
    "海景/海岸",
    "登山/森林",
    "古蹟/文化",
    "其他",
)


def normalize_city_filter(city_filter: str | None) -> str | None:
    if city_filter is None:
        return None
    cleaned = str(city_filter).strip()
    if not cleaned or cleaned == ALL_CITIES_LABEL:
        return None
    return normalize_city(cleaned)


def build_query_signature(
    query_text: str,
    city_filter: str | None,
    top_k: int,
    use_rag: bool,
) -> tuple[str, str, int, bool]:
    normalized_query = str(query_text or "").strip()
    normalized_city = normalize_city_filter(city_filter) or ALL_CITIES_LABEL
    return (normalized_query, normalized_city, int(top_k), bool(use_rag))


def build_query_logs_table_ddl(
    table_name: str = QUERY_LOGS_TABLE,
) -> tuple[str, str, str]:
    base_name = table_name.split(".")[-1]
    create_table_sql = f"""
CREATE TABLE IF NOT EXISTS {table_name} (
    id SERIAL PRIMARY KEY,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    query_text TEXT NOT NULL,
    city_filter TEXT,
    top_k INTEGER,
    use_rag BOOLEAN,
    matched_attraction_ids TEXT[] DEFAULT '{{}}'::TEXT[],
    matched_attraction_names TEXT[] DEFAULT '{{}}'::TEXT[],
    hit_count INTEGER,
    llm_model TEXT,
    llm_response TEXT,
    retrieval_ms DOUBLE PRECISION,
    generation_ms DOUBLE PRECISION,
    status TEXT NOT NULL CHECK (status IN ('success', 'error', 'empty')),
    error_message TEXT
);
"""
    create_created_at_idx_sql = (
        f"CREATE INDEX IF NOT EXISTS idx_{base_name}_created_at "
        f"ON {table_name} (created_at DESC);"
    )
    create_status_idx_sql = (
        f"CREATE INDEX IF NOT EXISTS idx_{base_name}_status "
        f"ON {table_name} (status);"
    )
    return create_table_sql, create_created_at_idx_sql, create_status_idx_sql


def build_query_logs_view_ddl(
    source_table: str = QUERY_LOGS_TABLE,
    view_name: str = QUERY_LOGS_BI_VIEW,
) -> tuple[str, str]:
    drop_view_sql = f"DROP VIEW IF EXISTS {view_name};"
    create_view_sql = f"""
CREATE OR REPLACE VIEW {view_name} AS
SELECT
    id,
    created_at,
    (created_at AT TIME ZONE 'Asia/Taipei')::DATE AS query_date,
    EXTRACT(HOUR FROM (created_at AT TIME ZONE 'Asia/Taipei'))::INTEGER AS query_hour,
    query_text,
    COALESCE(NULLIF(BTRIM(city_filter), ''), '{ALL_CITIES_LABEL}') AS city_filter,
    top_k,
    use_rag,
    CASE
        WHEN COALESCE(use_rag, FALSE) THEN 1
        ELSE 0
    END AS use_rag_flag,
    COALESCE(array_to_string(matched_attraction_ids, ', '), '') AS matched_attraction_ids_text,
    COALESCE(array_to_string(matched_attraction_names, ', '), '') AS matched_attraction_names_text,
    COALESCE(hit_count, 0) AS hit_count,
    CASE
        WHEN COALESCE(hit_count, 0) > 0 THEN 1
        ELSE 0
    END AS has_hit_flag,
    CASE
        WHEN query_text ~ '(長輩|老人|銀髮|父母|爸媽|阿公|阿嬤|輪椅|無障礙|平緩|不累|輕鬆走)' THEN '長輩/無障礙'
        WHEN query_text ~ '(親子|小孩|兒童|小朋友|家庭|溜滑梯|放電|推車|動物園|水族|農場|牧場|觀光工廠)' THEN '親子/家庭'
        WHEN query_text ~ '(溫泉|泡湯|湯屋|冷泉|碳酸泉|硫磺泉)' THEN '溫泉/泡湯'
        WHEN query_text ~ '(夜景|夕陽|日落|日出|星空|觀星|觀景|看海吹風)' THEN '夜景/夕陽'
        WHEN query_text ~ '(海景|看海|海岸|海邊|沙灘|海灘|漁港|燈塔|濱海|離島|吹海風|海風|浪)' THEN '海景/海岸'
        WHEN query_text ~ '(登山|爬山|森林|步道|古道|山林|神木|吊橋|瀑布|露營|健行|吸收芬多精)' THEN '登山/森林'
        WHEN query_text ~ '(古蹟|歷史|老街|博物館|文化|廟|寺|宮|眷村|書院|古厝|洋樓|紀念館|鐵道)' THEN '古蹟/文化'
        ELSE '其他'
    END AS query_theme,
    llm_model,
    llm_response,
    COALESCE(retrieval_ms, 0.0) AS retrieval_ms,
    COALESCE(generation_ms, 0.0) AS generation_ms,
    ROUND((COALESCE(retrieval_ms, 0.0) + COALESCE(generation_ms, 0.0))::NUMERIC, 2)::DOUBLE PRECISION AS total_latency_ms,
    status,
    CASE
        WHEN status = 'error' THEN 1
        ELSE 0
    END AS is_error_flag,
    error_message
FROM {source_table};
"""
    return drop_view_sql, create_view_sql


def init_query_logs_table(
    engine: Engine | None = None,
    safe: bool = False,
) -> bool:
    try:
        target_engine = engine if engine is not None else get_shared_engine()
        create_table_sql, idx_time_sql, idx_status_sql = build_query_logs_table_ddl()
        drop_view_sql, create_view_sql = build_query_logs_view_ddl()
        with target_engine.begin() as conn:
            conn.execute(text(create_table_sql))
            conn.execute(text(idx_time_sql))
            conn.execute(text(idx_status_sql))
            conn.execute(text(drop_view_sql))
            conn.execute(text(create_view_sql))
        return True
    except Exception as exc:
        detail = f"[{type(exc).__name__}] {str(exc).strip() or repr(exc)}"
        print(f"[QueryLogger Warning] 初始化 query_logs 失敗：{detail}", file=sys.stderr, flush=True)
        if safe:
            return False
        raise


def log_query_event(
    query_text: str,
    city_filter: str | None = None,
    top_k: int = 5,
    use_rag: bool = True,
    attractions: list[dict[str, Any]] | None = None,
    matched_attraction_ids: list[str] | None = None,
    matched_attraction_names: list[str] | None = None,
    llm_model: str | None = None,
    llm_response: str | None = None,
    retrieval_ms: float | None = None,
    generation_ms: float | None = None,
    status: str = "success",
    error_message: str | None = None,
    engine: Engine | None = None,
    connection: Connection | None = None,
    table_name: str = QUERY_LOGS_TABLE,
) -> int | None:
    try:
        clean_query = str(query_text or "").strip()
        if not clean_query:
            raise ValueError("query_text 不可為空字串。")
        if status not in VALID_STATUSES:
            raise ValueError(f"不支援的 status 值：{status}")

        normalized_city = normalize_city_filter(city_filter)

        if matched_attraction_ids is not None:
            ids_list = [str(x) for x in matched_attraction_ids if x is not None and str(x).strip()]
        elif attractions is not None:
            ids_list = [str(item["id"]) for item in attractions if item.get("id")]
        else:
            ids_list = []

        if matched_attraction_names is not None:
            names_list = [str(x) for x in matched_attraction_names if x is not None and str(x).strip()]
        elif attractions is not None:
            names_list = [str(item["name"]) for item in attractions if item.get("name")]
        else:
            names_list = []

        hit_count = len(attractions) if attractions is not None else max(len(ids_list), len(names_list))

        insert_sql = text(
            f"""
            INSERT INTO {table_name} (
                query_text,
                city_filter,
                top_k,
                use_rag,
                matched_attraction_ids,
                matched_attraction_names,
                hit_count,
                llm_model,
                llm_response,
                retrieval_ms,
                generation_ms,
                status,
                error_message
            )
            VALUES (
                :query_text,
                :city_filter,
                :top_k,
                :use_rag,
                CAST(:matched_attraction_ids AS TEXT[]),
                CAST(:matched_attraction_names AS TEXT[]),
                :hit_count,
                :llm_model,
                :llm_response,
                :retrieval_ms,
                :generation_ms,
                :status,
                :error_message
            )
            RETURNING id;
            """
        )

        params: dict[str, Any] = {
            "query_text": clean_query,
            "city_filter": normalized_city,
            "top_k": int(top_k),
            "use_rag": bool(use_rag),
            "matched_attraction_ids": ids_list,
            "matched_attraction_names": names_list,
            "hit_count": int(hit_count),
            "llm_model": str(llm_model).strip() if llm_model else None,
            "llm_response": str(llm_response).strip() if llm_response else None,
            "retrieval_ms": round(float(retrieval_ms), 2) if retrieval_ms is not None else None,
            "generation_ms": round(float(generation_ms), 2) if generation_ms is not None else None,
            "status": status,
            "error_message": str(error_message).strip() if error_message else None,
        }

        if connection is not None:
            inserted_id = connection.execute(insert_sql, params).scalar_one()
            return int(inserted_id)

        target_engine = engine if engine is not None else get_shared_engine()
        with target_engine.begin() as conn:
            inserted_id = conn.execute(insert_sql, params).scalar_one()
            return int(inserted_id)
    except Exception as exc:
        detail = f"[{type(exc).__name__}] {str(exc).strip() or repr(exc)}"
        print(f"[QueryLogger Warning] 寫入 query_logs 失敗：{detail}", file=sys.stderr, flush=True)
        return None


def get_powerbi_v2_connection_info() -> dict[str, Any]:
    cfg = get_db_config()
    return {
        "host": cfg.host,
        "port": cfg.port,
        "server_input": f"{cfg.host}:{cfg.port}",
        "database": cfg.database,
        "schema": "public",
        "table_name": QUERY_LOGS_TABLE,
        "view_name": QUERY_LOGS_BI_VIEW,
        "user": cfg.user,
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(errors="replace")

    print("=" * 76)
    print("=== Phase 10: Query Logs Table & Power BI V2 View Setup ===")
    print("=" * 76)

    try:
        engine = get_shared_engine()
        init_query_logs_table(engine=engine, safe=False)
        print(f"[DDL] CREATE TABLE IF NOT EXISTS {QUERY_LOGS_TABLE} -> SUCCESS")
        print(f"[DDL] CREATE OR REPLACE VIEW {QUERY_LOGS_BI_VIEW} -> SUCCESS")

        with engine.connect() as conn:
            total_logs = int(
                conn.execute(text(f"SELECT COUNT(*) FROM {QUERY_LOGS_TABLE};")).scalar_one()
            )
            recent_rows = conn.execute(
                text(
                    f"SELECT id, query_date, query_text, city_filter, hit_count, status "
                    f"FROM {QUERY_LOGS_BI_VIEW} ORDER BY id DESC LIMIT 5;"
                )
            ).mappings().all()

        print(f"\n[Query 1] SELECT COUNT(*) FROM {QUERY_LOGS_TABLE}; -> {total_logs}")
        print(
            f"\n[Query 2] SELECT id, query_date, query_text, city_filter, hit_count, status "
            f"FROM {QUERY_LOGS_BI_VIEW} ORDER BY id DESC LIMIT 5;"
        )
        if not recent_rows:
            print("  (目前尚無查詢日誌紀錄)")
        else:
            for row in recent_rows:
                print(
                    f"  id={row['id']} | date={row['query_date']} | city={row['city_filter']} | "
                    f"hits={row['hit_count']} | status={row['status']} | query={row['query_text']}"
                )

        conn_info = get_powerbi_v2_connection_info()
        print("\n[Power BI V2 Connection Summary]")
        print(f"  Server / Host : {conn_info['server_input']}")
        print(f"  Database      : {conn_info['database']}")
        print(f"  Schema        : {conn_info['schema']}")
        print(f"  View Name     : {conn_info['view_name']}")
    finally:
        dispose_shared_engine()


if __name__ == "__main__":
    main()
