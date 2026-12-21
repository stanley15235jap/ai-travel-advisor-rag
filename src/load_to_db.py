import math
import sys
import time
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy import text

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.db import get_engine  # noqa: E402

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
    """將 pandas NaN / NA 轉為 Python None，以對應 PostgreSQL NULL。"""
    if val is None:
        return None
    if isinstance(val, float) and math.isnan(val):
        return None
    if pd.isna(val):
        return None
    return val


def load_csv_records(csv_path: Path) -> list[dict[str, Any]]:
    """讀取清洗後 CSV 並轉換為乾淨的字典列表 (NaN -> None)。"""
    if not csv_path.exists():
        raise FileNotFoundError(f"找不到清洗後的 CSV 檔案: {csv_path}")

    df = pd.read_csv(csv_path, encoding="utf-8-sig")
    missing_cols = [c for c in EXPECTED_COLUMNS if c not in df.columns]
    if missing_cols:
        raise ValueError(f"CSV 缺少預期欄位: {missing_cols}")

    df = df[EXPECTED_COLUMNS]
    raw_records = df.to_dict(orient="records")
    cleaned_records = [
        {k: sanitize_value(v) for k, v in row.items()}
        for row in raw_records
    ]
    return cleaned_records


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(errors="replace")

    print("=" * 72)
    print("=== Phase 4：資料寫入 PostgreSQL (ETL - Load) ===")
    print("=" * 72)

    print(f"[Read] 正在讀取 CSV: {CSV_INPUT_PATH}")
    records = load_csv_records(CSV_INPUT_PATH)
    total_records = len(records)
    print(f"[Read] 成功載入 {total_records:,} 筆資料 (NaN 已轉換為 SQL NULL)。")
    print(f"[Schema] 建表語法已記錄於: {SCHEMA_SQL_PATH}")

    engine = get_engine()

    # 1. 建立資料表與批次冪等 Upsert 寫入
    start_time = time.perf_counter()
    with engine.begin() as conn:
        print("\n[DDL] 執行 CREATE TABLE IF NOT EXISTS attractions ...")
        conn.execute(text(CREATE_TABLE_SQL))
        print("[DDL] 資料表 attractions 檢查/建立完成 (主鍵: id TEXT PRIMARY KEY)。")

        print(f"[Load] 開始批次冪等寫入 (ON CONFLICT (id) DO UPDATE, batch_size={BATCH_SIZE}) ...")
        upsert_stmt = text(UPSERT_SQL)
        written = 0
        for start_idx in range(0, total_records, BATCH_SIZE):
            batch = records[start_idx : start_idx + BATCH_SIZE]
            conn.execute(upsert_stmt, batch)
            written += len(batch)
            print(f"  -> 已寫入 {written:>5,} / {total_records:,} 筆")

    elapsed = time.perf_counter() - start_time
    print(f"[Load] 資料寫入完成！共處理 {total_records:,} 筆，寫入耗時 {elapsed:.2f} 秒。")

    # 2. 資料庫端 SQL 驗證查詢
    print("\n" + "=" * 72)
    print("=== PostgreSQL 資料庫端 SQL 驗證查詢結果 ===")
    print("=" * 72)

    with engine.connect() as conn:
        # 驗證 1: 總筆數
        q1 = "SELECT COUNT(*) FROM attractions;"
        total_in_db = conn.execute(text(q1)).scalar_one()
        print(f"\n[Query 1] {q1}")
        print(f"  count = {total_in_db:,}")

        # 驗證 2: 縣市分布前 10 名
        q2 = "SELECT city, COUNT(*) AS cnt FROM attractions GROUP BY city ORDER BY cnt DESC LIMIT 10;"
        top_cities = conn.execute(text(q2)).fetchall()
        print(f"\n[Query 2] {q2}")
        print(f"  {'排名':<4} | {'縣市 (city)':<10} | {'筆數 (cnt)':>8}")
        print("  " + "-" * 32)
        for rank, (city, cnt) in enumerate(top_cities, start=1):
            print(f"  {rank:<6} | {str(city):<12} | {cnt:>8,}")

        # 驗證 3: 抽查前 3 筆資料
        q3 = "SELECT id, name, city, latitude, longitude FROM attractions LIMIT 3;"
        sample_rows = conn.execute(text(q3)).fetchall()
        print(f"\n[Query 3] {q3}")
        for idx, row in enumerate(sample_rows, start=1):
            print(
                f"  [{idx}] id={row[0]} | name={row[1]} | city={row[2]} | "
                f"latitude={row[3]} | longitude={row[4]}"
            )

    print("\n[Done] Phase 4 資料入庫與驗證全部完成！")


if __name__ == "__main__":
    main()
