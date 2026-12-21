from collections.abc import Callable
import math
from pathlib import Path
import sys
import time
from typing import Any
import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.db import get_engine

CSV_INPUT_PATH = PROJECT_ROOT / "data" / "processed" / "clean_attractions.csv"
SCHEMA_SQL_PATH = PROJECT_ROOT / "sql" / "schema.sql"
BATCH_SIZE = 1000

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS attractions (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    city TEXT,
    town TEXT,
    description TEXT,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    traffic_info TEXT,
    parking_info TEXT,
    fee_info TEXT,
    service_time TEXT,
    tags TEXT,
    website_url TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""

UPSERT_SQL = """
INSERT INTO attractions (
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
    website_url
) VALUES (
    :id,
    :name,
    :city,
    :town,
    :description,
    :latitude,
    :longitude,
    :traffic_info,
    :parking_info,
    :fee_info,
    :service_time,
    :tags,
    :website_url
)
ON CONFLICT (id) DO UPDATE SET
    name = EXCLUDED.name,
    city = EXCLUDED.city,
    town = EXCLUDED.town,
    description = EXCLUDED.description,
    latitude = EXCLUDED.latitude,
    longitude = EXCLUDED.longitude,
    traffic_info = EXCLUDED.traffic_info,
    parking_info = EXCLUDED.parking_info,
    fee_info = EXCLUDED.fee_info,
    service_time = EXCLUDED.service_time,
    tags = EXCLUDED.tags,
    website_url = EXCLUDED.website_url;
"""

EXPECTED_COLUMNS = [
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
]


def sanitize_value(val: Any) -> Any:
    if val is None:
        return None
    if isinstance(val, float) and math.isnan(val):
        return None
    if pd.isna(val):
        return None
    return val


def dataframe_to_db_records(df: pd.DataFrame) -> list[dict[str, Any]]:
    missing_cols = [c for c in EXPECTED_COLUMNS if c not in df.columns]
    if missing_cols:
        raise ValueError(f"資料缺少預期欄位: {missing_cols}")
    subset = df[EXPECTED_COLUMNS]
    raw_records = subset.to_dict(orient="records")
    return [{k: sanitize_value(v) for k, v in row.items()} for row in raw_records]


def load_csv_records(csv_path: Path) -> list[dict[str, Any]]:
    if not csv_path.exists():
        raise FileNotFoundError(f"找不到清洗後的 CSV 檔案: {csv_path}")
    df = pd.read_csv(csv_path, encoding="utf-8-sig")
    return dataframe_to_db_records(df)


def upsert_attractions_records(
    engine: Engine,
    records: list[dict[str, Any]],
    batch_size: int = BATCH_SIZE,
    ensure_table: bool = True,
    progress_callback: Callable[[int, int], None] | None = None,
) -> int:
    total_records = len(records)
    upsert_stmt = text(UPSERT_SQL)
    written = 0

    with engine.begin() as conn:
        if ensure_table:
            conn.execute(text(CREATE_TABLE_SQL))
        for start_idx in range(0, total_records, batch_size):
            batch = records[start_idx : start_idx + batch_size]
            conn.execute(upsert_stmt, batch)
            written += len(batch)
            if progress_callback:
                progress_callback(written, total_records)

    return written


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(errors="replace")

    print("=" * 72)
    print("=== Phase 4：資料寫入 PostgreSQL (ETL - Load) ===")
    print("=" * 72)

    records = load_csv_records(CSV_INPUT_PATH)
    total_records = len(records)
    engine = get_engine()

    start_time = time.perf_counter()
    upsert_attractions_records(
        engine=engine,
        records=records,
        batch_size=BATCH_SIZE,
        ensure_table=True,
        progress_callback=lambda done, total: print(f"  -> 已寫入 {done:>5,} / {total:,} 筆"),
    )
    elapsed = time.perf_counter() - start_time
    print(f"[Load] 資料寫入完成！共處理 {total_records:,} 筆，寫入耗時 {elapsed:.2f} 秒。")


if __name__ == "__main__":
    main()
