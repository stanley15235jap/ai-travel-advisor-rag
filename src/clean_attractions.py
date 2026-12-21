import json
import re
import sys
from pathlib import Path
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_INPUT_PATH = PROJECT_ROOT / "data" / "raw" / "attractions.json"
PROCESSED_OUTPUT_PATH = PROJECT_ROOT / "data" / "processed" / "clean_attractions.csv"

# 台灣合理經緯度範圍（含離島：金門、馬祖、澎湖、蘭嶼、小琉球等）
LAT_MIN, LAT_MAX = 21.5, 26.5
LON_MIN, LON_MAX = 118.0, 122.5

# 移除不可見控制字元與零寬字元，並將換行/Tab/連續空白正規化為單一空白
CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u200b\ufeff]")
MULTI_SPACE_RE = re.compile(r"[\r\n\t\u3000 ]+")

TEXT_COLUMNS = [
    "id",
    "name",
    "city",
    "town",
    "description",
    "traffic_info",
    "parking_info",
    "fee_info",
    "service_time",
    "tags",
    "website_url",
]

OUTPUT_COLUMNS = [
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


def clean_text(value: object) -> str:
    """清除前後空白、連續空白與異常控制字元，若為 None 則回傳空字串。"""
    if value is None:
        return ""
    text = str(value)
    text = CONTROL_CHAR_RE.sub("", text)
    text = MULTI_SPACE_RE.sub(" ", text)
    return text.strip()


def extract_location_field(record: dict, field_name: str) -> str:
    """
    優先取 PostalAddress.<field_name>；
    若 PostalAddress 為空或該欄位無值，改取 LocatedCities[0].<field_name>；
    若仍無則回傳空字串。
    """
    postal = record.get("PostalAddress")
    if isinstance(postal, dict):
        val = clean_text(postal.get(field_name))
        if val:
            return val

    located_cities = record.get("LocatedCities")
    if isinstance(located_cities, list) and len(located_cities) > 0:
        first_loc = located_cities[0]
        if isinstance(first_loc, dict):
            val = clean_text(first_loc.get(field_name))
            if val:
                return val

    return ""


def flatten_tags(tags_value: object) -> str:
    """將 Tags 陣列清理後以 ', ' 串接為單一字串，空陣列回傳空字串。"""
    if not isinstance(tags_value, list) or len(tags_value) == 0:
        return ""
    cleaned_tags = []
    for tag in tags_value:
        t = clean_text(tag)
        if t:
            cleaned_tags.append(t)
    return ", ".join(cleaned_tags)


def flatten_record(record: dict) -> dict:
    """將單筆原始 TDX JSON 物件展平並映射為目標欄位結構。"""
    return {
        "id": clean_text(record.get("AttractionID")),
        "name": clean_text(record.get("AttractionName")),
        "city": extract_location_field(record, "City"),
        "town": extract_location_field(record, "Town"),
        "description": clean_text(record.get("Description")),
        "latitude": record.get("PositionLat"),
        "longitude": record.get("PositionLon"),
        "traffic_info": clean_text(record.get("TrafficInfo")),
        "parking_info": clean_text(record.get("ParkingInfo")),
        "fee_info": clean_text(record.get("FeeInfo")),
        "service_time": clean_text(record.get("ServiceTimeInfo")),
        "tags": flatten_tags(record.get("Tags")),
        "website_url": clean_text(record.get("WebsiteUrl")),
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(errors="replace")

    if not RAW_INPUT_PATH.exists():
        print(f"[ERROR] 找不到原始資料檔案: {RAW_INPUT_PATH}", file=sys.stderr)
        sys.exit(1)

    with RAW_INPUT_PATH.open("r", encoding="utf-8") as f:
        raw_records = json.load(f)

    raw_count = len(raw_records)

    # 1. 展平欄位並轉為 DataFrame
    flattened_rows = [flatten_record(rec) for rec in raw_records]
    df = pd.DataFrame(flattened_rows, columns=OUTPUT_COLUMNS)

    # 2. 移除 id 或 name 為空的無效資料
    valid_mask = (df["id"] != "") & (df["name"] != "")
    invalid_removed_count = int((~valid_mask).sum())
    df = df.loc[valid_mask].copy()

    # 3. 依 id 去重，保留第一筆
    before_dedup_count = len(df)
    df = df.drop_duplicates(subset=["id"], keep="first").reset_index(drop=True)
    duplicates_removed_count = before_dedup_count - len(df)
    final_count = len(df)

    # 4. 經緯度型別轉換與台灣合理範圍檢查
    df["latitude"] = pd.to_numeric(df["latitude"], errors="coerce").astype(float)
    df["longitude"] = pd.to_numeric(df["longitude"], errors="coerce").astype(float)

    raw_missing_coord_mask = df["latitude"].isna() | df["longitude"].isna()
    raw_missing_coord_count = int(raw_missing_coord_mask.sum())

    valid_coord_mask = (
        df["latitude"].notna()
        & df["longitude"].notna()
        & (df["latitude"] != 0.0)
        & (df["longitude"] != 0.0)
        & df["latitude"].between(LAT_MIN, LAT_MAX, inclusive="both")
        & df["longitude"].between(LON_MIN, LON_MAX, inclusive="both")
    )

    out_of_range_coord_count = int((~raw_missing_coord_mask & ~valid_coord_mask).sum())

    # 超出範圍或為 0 的座標設為 NaN，但保留該筆景點資料
    df.loc[~valid_coord_mask, ["latitude", "longitude"]] = np.nan
    total_missing_coord_count = int((~valid_coord_mask).sum())

    # 5. 關鍵欄位缺失統計
    missing_city_count = int((df["city"] == "").sum())
    missing_town_count = int((df["town"] == "").sum())
    missing_desc_count = int((df["description"] == "").sum())
    missing_tags_count = int((df["tags"] == "").sum())

    # 6. 輸出至 data/processed/clean_attractions.csv (utf-8-sig)
    PROCESSED_OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(PROCESSED_OUTPUT_PATH, index=False, encoding="utf-8-sig")

    file_size_bytes = PROCESSED_OUTPUT_PATH.stat().st_size
    file_size_mb = file_size_bytes / (1024 * 1024)

    # 7. 列印完整統計與驗收日誌
    print("=" * 72)
    print("=== Phase 3：資料清洗與欄位展平 (ETL - Transform) 統計報告 ===")
    print("=" * 72)

    print("\n[1] 筆數統計 (原始 vs. 清洗後)")
    print(f"  - 原始讀取總筆數                 : {raw_count:,} 筆")
    print(f"  - 移除無效資料 (id 或 name 為空) : {invalid_removed_count:,} 筆")
    print(f"  - 依 id 去重移除筆數             : {duplicates_removed_count:,} 筆")
    print(f"  - 最終輸出有效總筆數             : {final_count:,} 筆")

    print("\n[2] 關鍵欄位缺失統計")
    print(f"  - 缺少 city 的筆數               : {missing_city_count:,} 筆")
    print(f"  - 缺少 town 的筆數               : {missing_town_count:,} 筆")
    print(f"  - 缺少 description (或空字串)    : {missing_desc_count:,} 筆 (供後續向量檢索排除參考)")
    print(
        f"  - 缺少有效經緯度的總筆數         : {total_missing_coord_count:,} 筆 "
        f"(原始缺失: {raw_missing_coord_count:,} 筆 / 超出台灣範圍或為0而清空: {out_of_range_coord_count:,} 筆)"
    )
    print(f"  - (補充) 無 tags 標籤的筆數      : {missing_tags_count:,} 筆")

    print("\n[3] 輸出檔案資訊")
    print(f"  - 檔案路徑 : {PROCESSED_OUTPUT_PATH}")
    print(f"  - 檔案編碼 : utf-8-sig")
    print(f"  - 檔案大小 : {file_size_mb:.2f} MB ({file_size_bytes:,} bytes)")
    print(f"  - 欄位清單 (共 {len(df.columns)} 欄): {list(df.columns)}")

    print("\n[4] 前 3 筆清洗後資料摘要預覽")
    for idx, row in df.head(3).iterrows():
        desc_str = row["description"]
        desc_preview = desc_str[:30] + "..." if len(desc_str) > 30 else desc_str
        print(f"  --- 第 {idx + 1} 筆 ---")
        print(f"    id          : {row['id']}")
        print(f"    name        : {row['name']}")
        print(f"    city        : {row['city']} (town: {row['town']})")
        print(f"    latitude    : {row['latitude']}")
        print(f"    longitude   : {row['longitude']}")
        print(f"    tags        : {row['tags']}")
        print(f"    description : {desc_preview} (總長 {len(desc_str)} 字)")

    print("\n[Done] Phase 3 資料清洗與 CSV 匯出完成！")


if __name__ == "__main__":
    main()
