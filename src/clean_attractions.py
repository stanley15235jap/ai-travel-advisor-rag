import json
from pathlib import Path
import re
import sys
from typing import Any
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_INPUT_PATH = PROJECT_ROOT / "data" / "raw" / "attractions.json"
PROCESSED_OUTPUT_PATH = PROJECT_ROOT / "data" / "processed" / "clean_attractions.csv"

LAT_MIN, LAT_MAX = 21.5, 26.5
LON_MIN, LON_MAX = 118.0, 122.5

CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u200b\ufeff]")
MULTI_SPACE_RE = re.compile(r"[\r\n\t\u3000 ]+")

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
    if value is None:
        return ""
    text = str(value)
    text = CONTROL_CHAR_RE.sub("", text)
    text = MULTI_SPACE_RE.sub(" ", text)
    return text.strip()


def extract_location_field(record: dict, field_name: str) -> str:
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
    if not isinstance(tags_value, list) or len(tags_value) == 0:
        return ""
    cleaned_tags = [clean_text(tag) for tag in tags_value if clean_text(tag)]
    return ", ".join(cleaned_tags)


def flatten_record(record: dict) -> dict[str, Any]:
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


def transform_attractions_records(
    raw_records: list[dict[str, Any]],
    output_csv_path: Path | None = PROCESSED_OUTPUT_PATH,
) -> pd.DataFrame:
    flattened_rows = [flatten_record(rec) for rec in raw_records]
    df = pd.DataFrame(flattened_rows, columns=OUTPUT_COLUMNS)

    valid_mask = (df["id"] != "") & (df["name"] != "")
    df = df.loc[valid_mask].copy()
    df = df.drop_duplicates(subset=["id"], keep="first").reset_index(drop=True)

    df["latitude"] = pd.to_numeric(df["latitude"], errors="coerce").astype(float)
    df["longitude"] = pd.to_numeric(df["longitude"], errors="coerce").astype(float)

    valid_coord_mask = (
        df["latitude"].notna()
        & df["longitude"].notna()
        & (df["latitude"] != 0.0)
        & (df["longitude"] != 0.0)
        & df["latitude"].between(LAT_MIN, LAT_MAX, inclusive="both")
        & df["longitude"].between(LON_MIN, LON_MAX, inclusive="both")
    )
    df.loc[~valid_coord_mask, ["latitude", "longitude"]] = np.nan

    if output_csv_path is not None:
        output_csv_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(output_csv_path, index=False, encoding="utf-8-sig")

    return df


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
    df = transform_attractions_records(raw_records, output_csv_path=PROCESSED_OUTPUT_PATH)
    final_count = len(df)

    missing_city_count = int((df["city"] == "").sum())
    missing_desc_count = int((df["description"] == "").sum())
    total_missing_coord_count = int((df["latitude"].isna() | df["longitude"].isna()).sum())
    file_size_bytes = PROCESSED_OUTPUT_PATH.stat().st_size

    print("=" * 72)
    print("=== Phase 3：資料清洗與欄位展平 (ETL - Transform) 統計報告 ===")
    print("=" * 72)
    print(f"  - 原始讀取總筆數     : {raw_count:,} 筆")
    print(f"  - 最終輸出有效總筆數 : {final_count:,} 筆")
    print(f"  - 缺少 city 筆數     : {missing_city_count:,} 筆")
    print(f"  - 缺少 description   : {missing_desc_count:,} 筆")
    print(f"  - 缺少有效經緯度     : {total_missing_coord_count:,} 筆")
    print(f"  - 輸出檔案大小       : {file_size_bytes / (1024 * 1024):.2f} MB")


if __name__ == "__main__":
    main()
