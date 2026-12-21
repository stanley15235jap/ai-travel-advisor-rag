from pathlib import Path
import sys
import time
from typing import Any
from sentence_transformers import SentenceTransformer
from sqlalchemy import text
from sqlalchemy.engine import Engine

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.db import (
    dispose_shared_engine,
    get_embedding_config,
    get_shared_engine,
)
from src.embed_attractions import (
    detect_device,
    encode_texts,
    load_embedding_model,
)

RESULT_FIELDS: tuple[str, ...] = (
    "id",
    "name",
    "city",
    "town",
    "description",
    "latitude",
    "longitude",
    "traffic_info",
    "parking_info",
    "fee_info",
    "service_time",
    "tags",
    "website_url",
    "similarity",
)

TAIWAN_CITY_ORDER: tuple[str, ...] = (
    "臺北市",
    "新北市",
    "基隆市",
    "桃園市",
    "新竹市",
    "新竹縣",
    "苗栗縣",
    "臺中市",
    "彰化縣",
    "南投縣",
    "雲林縣",
    "嘉義市",
    "嘉義縣",
    "臺南市",
    "高雄市",
    "屏東縣",
    "宜蘭縣",
    "花蓮縣",
    "臺東縣",
    "澎湖縣",
    "金門縣",
    "連江縣",
)

CITY_ABBREVIATION_MAP: dict[str, str] = {
    "臺北": "臺北市",
    "新北": "新北市",
    "桃園": "桃園市",
    "臺中": "臺中市",
    "臺南": "臺南市",
    "高雄": "高雄市",
    "基隆": "基隆市",
    "宜蘭": "宜蘭縣",
    "苗栗": "苗栗縣",
    "彰化": "彰化縣",
    "南投": "南投縣",
    "雲林": "雲林縣",
    "屏東": "屏東縣",
    "花蓮": "花蓮縣",
    "臺東": "臺東縣",
    "澎湖": "澎湖縣",
    "金門": "金門縣",
    "連江": "連江縣",
}

_MODEL_CACHE: dict[tuple[str, str], SentenceTransformer] = {}


def normalize_city(city: str | None) -> str | None:
    if city is None:
        return None
    cleaned = str(city).strip()
    if not cleaned:
        return None
    normalized = cleaned.replace("台", "臺")
    return CITY_ABBREVIATION_MAP.get(normalized, normalized)


def list_available_cities(engine: Engine | None = None) -> list[str]:
    active_engine = engine if engine is not None else get_shared_engine()
    with active_engine.connect() as conn:
        rows = conn.execute(
            text(
                """
                SELECT DISTINCT city
                FROM attractions
                WHERE city IS NOT NULL AND city <> '';
                """
            )
        ).fetchall()

    db_cities = {str(r[0]).strip() for r in rows if r[0]}
    ordered = [c for c in TAIWAN_CITY_ORDER if c in db_cities]
    extras = sorted(db_cities - set(ordered))
    return ordered + extras


def get_cached_embedding_model() -> SentenceTransformer:
    cfg = get_embedding_config()
    device = detect_device()
    cache_key = (cfg.model_name, device)
    if cache_key not in _MODEL_CACHE:
        _MODEL_CACHE[cache_key] = load_embedding_model(cfg.model_name, device)
    return _MODEL_CACHE[cache_key]


def search_attractions(
    query: str,
    top_k: int = 5,
    city: str | None = None,
    engine: Engine | None = None,
    model: SentenceTransformer | None = None,
) -> list[dict[str, Any]]:
    if query is None or not str(query).strip():
        raise ValueError("查詢文字 query 不可為空字串。")
    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k <= 0:
        raise ValueError("參數 top_k 必須為大於 0 的正整數。")

    clean_query = str(query).strip()
    normalized_city = normalize_city(city)

    active_model = model if model is not None else get_cached_embedding_model()
    active_engine = engine if engine is not None else get_shared_engine()

    query_vector = encode_texts(active_model, [clean_query], batch_size=1)[0]

    where_clauses = ["embedding IS NOT NULL"]
    params: dict[str, Any] = {
        "query_vec": query_vector,
        "top_k": top_k,
    }
    if normalized_city is not None:
        where_clauses.append("city = :city")
        params["city"] = normalized_city

    where_sql = " AND ".join(where_clauses)
    sql = text(
        f"""
        SELECT
            id,
            name,
            city,
            town,
            description,
            latitude,
            longitude,
            traffic_info,
            parking_info,
            fee_info,
            service_time,
            tags,
            website_url,
            1 - (embedding <=> :query_vec) AS similarity
        FROM attractions
        WHERE {where_sql}
        ORDER BY embedding <=> :query_vec ASC
        LIMIT :top_k;
        """
    )

    with active_engine.begin() as conn:
        conn.execute(text("SET LOCAL hnsw.iterative_scan = 'strict_order';"))
        rows = conn.execute(sql, params).mappings().all()

    results: list[dict[str, Any]] = []
    for row in rows:
        results.append(
            {
                "id": row["id"],
                "name": row["name"],
                "city": row["city"],
                "town": row["town"],
                "description": row["description"],
                "latitude": row["latitude"],
                "longitude": row["longitude"],
                "traffic_info": row["traffic_info"],
                "parking_info": row["parking_info"],
                "fee_info": row["fee_info"],
                "service_time": row["service_time"],
                "tags": row["tags"],
                "website_url": row["website_url"],
                "similarity": round(float(row["similarity"]), 4),
            }
        )
    return results


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(errors="replace")

    cfg = get_embedding_config()
    device = detect_device()

    print("=" * 76)
    print("=== Phase 7: pgvector Semantic Search Benchmark ===")
    print("=" * 76)

    try:
        load_start = time.perf_counter()
        model = get_cached_embedding_model()
        load_elapsed = time.perf_counter() - load_start
        print(
            f"[Init] 模型快取載入完成 | device={device.upper()} | "
            f"model={cfg.model_name} | 載入耗時={load_elapsed:.2f}s"
        )

        engine = get_shared_engine()
        with engine.begin() as conn:
            conn.execute(text("CREATE INDEX IF NOT EXISTS idx_attractions_city ON attractions (city);"))

        test_cases: list[tuple[str, str | None]] = [
            ("想找海景放鬆的地方", None),
            ("適合親子同樂的森林步道", None),
            ("看夕陽吹海風、不用開車", "新北市"),
        ]

        for case_idx, (query_text, city_filter) in enumerate(test_cases, start=1):
            normalized = normalize_city(city_filter)
            q_start = time.perf_counter()
            hits = search_attractions(
                query=query_text,
                top_k=5,
                city=city_filter,
                engine=engine,
                model=model,
            )
            q_elapsed_ms = (time.perf_counter() - q_start) * 1000.0

            city_label = f"{city_filter} (正規化: {normalized})" if city_filter else "不限縣市"
            print("\n" + "-" * 76)
            print(
                f"[Test {case_idx}] 查詢: \"{query_text}\" | 縣市篩選: {city_label} | "
                f"回傳筆數: {len(hits)} | 單次查詢耗時: {q_elapsed_ms:.2f} ms ({q_elapsed_ms / 1000.0:.4f} s)"
            )
            print("-" * 76)

            for rank, item in enumerate(hits, start=1):
                desc = (item["description"] or "").strip()
                desc_preview = desc[:40] + "..." if len(desc) > 40 else desc
                loc = f"{item['city']} {item['town']}".strip()
                print(
                    f"  #{rank} | {item['name']} ({loc}) | "
                    f"similarity={item['similarity']:.4f}"
                )
                print(f"       介紹前40字: {desc_preview}")

        print("\n[Done] Phase 7 語意搜尋基準實測完成！")
    finally:
        dispose_shared_engine()


if __name__ == "__main__":
    main()
