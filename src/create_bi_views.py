from pathlib import Path
import sys
from typing import Any
from sqlalchemy import text
from sqlalchemy.engine import Engine

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.db import get_db_config, get_engine

BI_VIEW_NAME = "vw_attractions_bi"


def build_bi_view_ddl(
    source_table: str = "attractions",
    view_name: str = BI_VIEW_NAME,
) -> tuple[str, str]:
    drop_sql = f"DROP VIEW IF EXISTS {view_name};"
    create_sql = f"""
CREATE OR REPLACE VIEW {view_name} AS
WITH prepared AS (
    SELECT
        id,
        name,
        city,
        town,
        latitude,
        longitude,
        tags,
        website_url,
        COALESCE(name, '') || ' ' || COALESCE(tags, '') AS title_tags,
        COALESCE(name, '') || ' ' || COALESCE(description, '') || ' ' || COALESCE(tags, '') AS full_text
    FROM {source_table}
)
SELECT
    id,
    name,
    city,
    town,
    latitude,
    longitude,
    tags,
    website_url,
    CASE
        WHEN latitude IS NOT NULL AND longitude IS NOT NULL THEN 1
        ELSE 0
    END AS has_coordinates,
    CASE
        WHEN title_tags ~ '(溫泉|泡湯|湯屋|冷泉|碳酸泉|硫磺泉)' THEN '溫泉/泡湯'
        WHEN title_tags ~ '(夜景|觀景|夕陽|日出|星空|觀星|景觀台|觀景台|眺望)' THEN '夜景/觀景'
        WHEN title_tags ~ '(海景|海岸|海濱|沙灘|海灘|漁港|燈塔|濕地|海蝕|濱海|離島|潮間帶|觀海|海水浴場|灣|島|嶼)' THEN '海景/海岸'
        WHEN title_tags ~ '(森林|步道|登山|古道|吊橋|瀑布|溪流|神木|巨木|山林|林道|賞楓|國家公園|生態|水庫|湖|潭|埤)' THEN '森林/步道'
        WHEN title_tags ~ '(古蹟|歷史|老街|宮|廟|寺|祠|教堂|眷村|遺址|紀念館|博物館|文化|書院|古厝|大厝|洋樓|牌坊|砲台|故居|寶塔)' THEN '古蹟/歷史'
        WHEN title_tags ~ '(親子|公園|農場|牧場|觀光工廠|遊樂|動物園|水族|自行車|單車|露營|廣場)' THEN '親子/公園'
        WHEN full_text ~ '(溫泉|泡湯|湯屋|冷泉|碳酸泉|硫磺泉)' THEN '溫泉/泡湯'
        WHEN full_text ~ '(夜景|觀景台|夕陽|星空|觀星)' THEN '夜景/觀景'
        WHEN full_text ~ '(海景|海岸|海濱|沙灘|海灘|漁港|燈塔|濕地|海蝕|濱海|潮間帶|觀海|海水浴場)' THEN '海景/海岸'
        WHEN full_text ~ '(森林|步道|登山|古道|吊橋|瀑布|神木|巨木|林道|賞楓|國家公園|自然生態|水庫)' THEN '森林/步道'
        WHEN full_text ~ '(古蹟|歷史|老街|宮|廟|寺|祠|教堂|眷村|遺址|紀念館|博物館|文化園區|書院|古厝|大厝|洋樓|牌坊|砲台|故居)' THEN '古蹟/歷史'
        WHEN full_text ~ '(親子|公園|農場|牧場|觀光工廠|遊樂|動物園|水族|自行車道|露營)' THEN '親子/公園'
        ELSE '其他'
    END AS theme_category,
    CASE
        WHEN full_text ~ '(海景|海岸|海濱|沙灘|海灘|漁港|燈塔|濕地|海蝕|濱海|離島|潮間帶|觀海|海水浴場)' THEN 1
        ELSE 0
    END AS is_seaview,
    CASE
        WHEN full_text ~ '(森林|步道|登山|古道|吊橋|瀑布|溪流|神木|巨木|山林|林道|賞楓|國家公園|自然生態|水庫)' THEN 1
        ELSE 0
    END AS is_forest_trail,
    CASE
        WHEN full_text ~ '(古蹟|歷史|老街|宮|廟|寺|祠|教堂|眷村|遺址|紀念館|博物館|文化園區|書院|古厝|大厝|洋樓|牌坊|砲台|故居|寶塔)' THEN 1
        ELSE 0
    END AS is_historic,
    CASE
        WHEN full_text ~ '(溫泉|泡湯|湯屋|冷泉|碳酸泉|硫磺泉)' THEN 1
        ELSE 0
    END AS is_hotspring,
    CASE
        WHEN full_text ~ '(親子|公園|農場|牧場|觀光工廠|遊樂|動物園|水族|自行車道|單車|露營|廣場)' THEN 1
        ELSE 0
    END AS is_family,
    CASE
        WHEN full_text ~ '(夜景|觀景|夕陽|日出|星空|觀星|景觀台|觀景台|眺望)' THEN 1
        ELSE 0
    END AS is_nightview
FROM prepared;
"""
    return drop_sql, create_sql


def create_bi_view(engine: Engine) -> None:
    drop_sql, create_sql = build_bi_view_ddl()
    with engine.begin() as conn:
        conn.execute(text(drop_sql))
        conn.execute(text(create_sql))


def fetch_bi_view_stats(engine: Engine) -> tuple[int, list[tuple[str, int]]]:
    count_query = f"SELECT COUNT(*) FROM {BI_VIEW_NAME};"
    category_query = (
        f"SELECT theme_category, COUNT(*) AS cnt "
        f"FROM {BI_VIEW_NAME} "
        f"GROUP BY theme_category "
        f"ORDER BY cnt DESC;"
    )
    with engine.connect() as conn:
        total_count = int(conn.execute(text(count_query)).scalar_one())
        rows = [
            (str(cat), int(cnt))
            for cat, cnt in conn.execute(text(category_query)).fetchall()
        ]
    return total_count, rows


def get_powerbi_connection_info() -> dict[str, Any]:
    cfg = get_db_config()
    return {
        "host": cfg.host,
        "port": cfg.port,
        "server_input": f"{cfg.host}:{cfg.port}",
        "database": cfg.database,
        "schema": "public",
        "view_name": BI_VIEW_NAME,
        "user": cfg.user,
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(errors="replace")

    engine = get_engine()
    print("=" * 72)
    print("=== Phase 5-A: Power BI View (vw_attractions_bi) Setup & Verification ===")
    print("=" * 72)

    create_bi_view(engine)
    print(f"[DDL] DROP VIEW IF EXISTS & CREATE OR REPLACE VIEW {BI_VIEW_NAME} -> SUCCESS")

    total_count, category_rows = fetch_bi_view_stats(engine)

    print(f"\n[Query 1] SELECT COUNT(*) FROM {BI_VIEW_NAME};")
    print(f"  count = {total_count:,}")

    print(
        f"\n[Query 2] SELECT theme_category, COUNT(*) AS cnt "
        f"FROM {BI_VIEW_NAME} GROUP BY theme_category ORDER BY cnt DESC;"
    )
    print(f"  {'主題分類 (theme_category)':<16} | {'筆數 (cnt)':>10} | {'占比 (%)':>8}")
    print("  " + "-" * 44)
    for category, cnt in category_rows:
        pct = (cnt * 100.0 / total_count) if total_count else 0.0
        print(f"  {category:<22} | {cnt:>10,} | {pct:>7.2f}%")

    conn_info = get_powerbi_connection_info()
    print("\n[Power BI Desktop Connection Summary]")
    print(f"  Server / Host : {conn_info['host']} (Power BI Server 欄位可填 {conn_info['server_input']})")
    print(f"  Port          : {conn_info['port']}")
    print(f"  Database      : {conn_info['database']}")
    print(f"  Schema        : {conn_info['schema']}")
    print(f"  View Name     : {conn_info['view_name']}")
    print(f"  User          : {conn_info['user']} (密碼請使用 .env 內的 DB_PASSWORD)")


if __name__ == "__main__":
    main()
