from collections.abc import Callable
from pathlib import Path
import re
import sys
import time
import numpy as np
from sentence_transformers import SentenceTransformer
from sqlalchemy import text
from sqlalchemy.engine import Engine
import torch

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.db import get_embedding_config, get_engine

HNSW_INDEX_NAME = "idx_attractions_embedding_hnsw"
DEFAULT_BATCH_SIZE = 64
VECTOR_DIM_PATTERN = re.compile(r"^vector\((\d+)\)$")


def detect_device() -> str:
    return "cuda" if torch.cuda.is_available() else "cpu"


def load_embedding_model(model_name: str, device: str) -> SentenceTransformer:
    try:
        return SentenceTransformer(model_name, device=device, local_files_only=True)
    except Exception:
        return SentenceTransformer(model_name, device=device)


def compose_attraction_text(
    name: str | None,
    city: str | None,
    town: str | None,
    tags: str | None,
    description: str | None,
) -> str:
    clean_name = (name or "").strip()
    clean_city = (city or "").strip()
    clean_town = (town or "").strip()
    clean_tags = (tags or "").strip()
    clean_desc = (description or "").strip()

    location = " ".join(part for part in (clean_city, clean_town) if part)
    segments = [
        f"景點名稱：{clean_name}",
        f"縣市：{location}",
    ]
    if clean_tags:
        segments.append(f"標籤：{clean_tags}")
    segments.append(f"介紹：{clean_desc}")
    return "｜".join(segments)


def encode_texts(
    model: SentenceTransformer,
    texts: list[str],
    batch_size: int = DEFAULT_BATCH_SIZE,
) -> np.ndarray:
    vectors = model.encode(
        texts,
        batch_size=batch_size,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False,
    )
    return np.asarray(vectors, dtype=np.float32)


def ensure_embedding_column(
    engine: Engine,
    expected_dim: int,
    table_name: str = "attractions",
) -> None:
    dim_int = int(expected_dim)
    with engine.begin() as conn:
        conn.execute(
            text(f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS embedding vector({dim_int});")
        )
        formatted_type = conn.execute(
            text(
                """
                SELECT pg_catalog.format_type(a.atttypid, a.atttypmod)
                FROM pg_catalog.pg_attribute a
                JOIN pg_catalog.pg_class c ON a.attrelid = c.oid
                JOIN pg_catalog.pg_namespace n ON c.relnamespace = n.oid
                WHERE n.nspname = 'public'
                  AND c.relname = :table_name
                  AND a.attname = 'embedding'
                  AND a.attnum > 0
                  AND NOT a.attisdropped;
                """
            ),
            {"table_name": table_name},
        ).scalar_one_or_none()

    if not formatted_type:
        raise RuntimeError(f"找不到資料表欄位 public.{table_name}.embedding")

    match = VECTOR_DIM_PATTERN.match(str(formatted_type).strip())
    if not match:
        raise ValueError(f"欄位 public.{table_name}.embedding 型別異常: {formatted_type}")

    actual_dim = int(match.group(1))
    if actual_dim != dim_int:
        raise ValueError(
            f"維度不一致：public.{table_name}.embedding 目前為 vector({actual_dim})，"
            f"但 EMBEDDING_DIM 設定為 {dim_int}。請先重置向量欄位與索引後再重新編碼。"
        )


def embed_pending_attractions(
    engine: Engine,
    model: SentenceTransformer,
    batch_size: int = DEFAULT_BATCH_SIZE,
    table_name: str = "attractions",
    log_progress: bool = True,
    progress_callback: Callable[[int, int], None] | None = None,
) -> int:
    with engine.connect() as conn:
        pending_rows = conn.execute(
            text(
                f"""
                SELECT id, name, city, town, tags, description
                FROM {table_name}
                WHERE embedding IS NULL
                ORDER BY id;
                """
            )
        ).fetchall()

    total_pending = len(pending_rows)
    if total_pending == 0:
        if log_progress:
            print("[Embed] 待向量化筆數為 0 (全數資料已完成 embedding，略過重複計算)。")
        return 0

    if log_progress:
        print(
            f"[Embed] 偵測到 {total_pending:,} 筆待向量化資料 "
            f"(batch_size={batch_size}, normalize_embeddings=True) ...",
            flush=True,
        )

    update_stmt = text(f"UPDATE {table_name} SET embedding = :embedding WHERE id = :id;")
    processed = 0
    total_batches = (total_pending + batch_size - 1) // batch_size
    start_ts = time.perf_counter()

    for batch_idx, start_idx in enumerate(range(0, total_pending, batch_size), start=1):
        chunk = pending_rows[start_idx : start_idx + batch_size]
        texts = [
            compose_attraction_text(
                name=row[1],
                city=row[2],
                town=row[3],
                tags=row[4],
                description=row[5],
            )
            for row in chunk
        ]
        vectors = encode_texts(model, texts, batch_size=batch_size)
        payload = [
            {"id": row[0], "embedding": vec}
            for row, vec in zip(chunk, vectors)
        ]

        with engine.begin() as conn:
            conn.execute(update_stmt, payload)

        processed += len(chunk)
        if progress_callback is not None:
            progress_callback(processed, total_pending)
        if log_progress and (batch_idx == 1 or batch_idx % 10 == 0 or processed == total_pending):
            elapsed = time.perf_counter() - start_ts
            rate = processed / elapsed if elapsed > 0 else 0.0
            print(
                f"  -> [Batch {batch_idx:02d}/{total_batches:02d}] "
                f"已寫入 {processed:>5,} / {total_pending:,} 筆 "
                f"(耗時 {elapsed:6.1f}s | 速率 {rate:5.1f} 筆/秒)",
                flush=True,
            )

    return processed


def ensure_hnsw_index(
    engine: Engine,
    table_name: str = "attractions",
    index_name: str = HNSW_INDEX_NAME,
) -> None:
    with engine.begin() as conn:
        conn.execute(
            text(
                f"""
                CREATE INDEX IF NOT EXISTS {index_name}
                    ON {table_name} USING hnsw (embedding vector_cosine_ops);
                """
            )
        )


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(errors="replace")

    cfg = get_embedding_config()
    device = detect_device()
    gpu_name = torch.cuda.get_device_name(0) if device == "cuda" else "無可用 CUDA GPU (自動切換 CPU)"

    print("=" * 72)
    print("=== Phase 6: Attractions Semantic Embedding & HNSW Indexing ===")
    print("=" * 72)
    print(f"[Device] 執行裝置       : {device.upper()} ({gpu_name})")
    print(f"[Device] PyTorch 版本   : {torch.__version__} (CUDA available: {torch.cuda.is_available()})")
    print(f"[Config] 模型名稱       : {cfg.model_name}")
    print(f"[Config] 設定向量維度   : {cfg.embedding_dim}")

    load_start = time.perf_counter()
    model = load_embedding_model(cfg.model_name, device)
    load_elapsed = time.perf_counter() - load_start
    actual_model_dim = model.get_embedding_dimension()
    print(
        f"[Model]  模型載入完成   : 耗時 {load_elapsed:.2f} 秒 | "
        f"模型輸出維度={actual_model_dim} | max_seq_length={model.max_seq_length}",
        flush=True,
    )

    if actual_model_dim != cfg.embedding_dim:
        raise ValueError(
            f"模型實際輸出維度 ({actual_model_dim}) 與 .env EMBEDDING_DIM ({cfg.embedding_dim}) 不一致！"
        )

    engine = get_engine()
    ensure_embedding_column(engine, expected_dim=cfg.embedding_dim)
    print(f"[Schema] 資料表欄位檢查 : public.attractions.embedding vector({cfg.embedding_dim}) 維度一致。", flush=True)

    embed_start = time.perf_counter()
    newly_embedded = embed_pending_attractions(
        engine,
        model,
        batch_size=DEFAULT_BATCH_SIZE,
        log_progress=True,
    )
    embed_elapsed = time.perf_counter() - embed_start
    print(
        f"[Embed]  向量化階段完成 : 本次寫入 {newly_embedded:,} 筆 | 向量化總耗時 {embed_elapsed:.2f} 秒。",
        flush=True,
    )

    idx_start = time.perf_counter()
    ensure_hnsw_index(engine)
    idx_elapsed = time.perf_counter() - idx_start
    print(
        f"[Index]  HNSW 索引就緒  : {HNSW_INDEX_NAME} (vector_cosine_ops) | 耗時 {idx_elapsed:.2f} 秒。",
        flush=True,
    )

    print("\n" + "=" * 72)
    print("=== PostgreSQL 向量寫入驗證查詢結果 ===")
    print("=" * 72)

    with engine.connect() as conn:
        q1 = "SELECT COUNT(*) AS total, COUNT(embedding) AS embedded_count FROM attractions;"
        total, embedded_count = conn.execute(text(q1)).fetchone()
        print(f"\n[Query 1] {q1}")
        print(f"  total = {total:,} | embedded_count = {embedded_count:,}")

        q2 = "SELECT id, name, vector_dims(embedding) AS dim FROM attractions WHERE embedding IS NOT NULL LIMIT 3;"
        sample_rows = conn.execute(text(q2)).fetchall()
        print(f"\n[Query 2] {q2}")
        for idx, (attr_id, attr_name, dim) in enumerate(sample_rows, start=1):
            print(f"  [{idx}] id={attr_id} | name={attr_name} | dim={dim}")

    print("\n[Done] Phase 6 景點向量化與 HNSW 索引建置全部完成！")


if __name__ == "__main__":
    main()
