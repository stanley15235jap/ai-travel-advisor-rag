from datetime import datetime, timedelta, timezone
import math
from typing import Any
from urllib.parse import quote, urlencode

TAIPEI_TZ = timezone(timedelta(hours=8))
MISSING_LABEL = "未提供"


def build_google_maps_url(item: dict[str, Any]) -> str:
    lat_raw = item.get("latitude")
    lon_raw = item.get("longitude")
    if lat_raw is not None and lon_raw is not None:
        lat_val = float(lat_raw)
        lon_val = float(lon_raw)
        if not math.isnan(lat_val) and not math.isnan(lon_val):
            params = {"api": "1", "destination": f"{lat_val:.6f},{lon_val:.6f}"}
            return f"https://www.google.com/maps/dir/?{urlencode(params)}"

    keyword = " ".join(
        str(item.get(field) or "").strip()
        for field in ("name", "city", "town")
        if str(item.get(field) or "").strip()
    )
    return f"https://www.google.com/maps/search/?{urlencode({'api': '1', 'query': keyword}, quote_via=quote)}"


def build_itinerary_markdown(
    query: str,
    city_label: str,
    top_k: int,
    answer: str,
    attractions: list[dict[str, Any]],
    model_name: str,
    generated_at: datetime | None = None,
) -> str:
    export_time = generated_at if generated_at is not None else datetime.now(TAIPEI_TZ)

    def field_text(value: Any) -> str:
        cleaned = str(value).strip() if value is not None else ""
        return cleaned if cleaned else MISSING_LABEL

    lines: list[str] = [
        "# AI 旅遊顧問行程建議",
        "",
        f"- 旅遊需求：{str(query).strip()}",
        f"- 縣市篩選：{city_label}",
        f"- 推薦景點數量：{int(top_k)}",
        f"- 生成模型：{model_name}",
        f"- 匯出時間：{export_time.strftime('%Y-%m-%d %H:%M')}（台灣時間）",
        "",
        "## AI 旅遊顧問建議",
        "",
        str(answer).strip(),
        "",
        "## 推薦景點清單",
        "",
    ]

    for rank, item in enumerate(attractions, start=1):
        location = " ".join(
            part for part in (str(item.get("city") or "").strip(), str(item.get("town") or "").strip()) if part
        ) or MISSING_LABEL
        sim_raw = item.get("similarity")
        sim_text = f"{float(sim_raw) * 100.0:.2f}%" if sim_raw is not None else MISSING_LABEL
        lines.extend(
            [
                f"### #{rank} {field_text(item.get('name'))}（{location}）",
                "",
                f"- 語意相似度：{sim_text}",
                f"- 交通資訊：{field_text(item.get('traffic_info'))}",
                f"- 停車資訊：{field_text(item.get('parking_info'))}",
                f"- 門票收費：{field_text(item.get('fee_info'))}",
                f"- 開放時間：{field_text(item.get('service_time'))}",
                f"- 官方網站：{field_text(item.get('website_url'))}",
                f"- Google Maps 導航：{build_google_maps_url(item)}",
                "",
            ]
        )

    lines.extend(
        [
            "---",
            "",
            "資料來源：交通部觀光署 TDX 開放觀光資料；行程建議由生成式 AI 依據上述景點資料產生，出發前請再次確認開放時間與交通資訊。",
            "",
        ]
    )
    return "\n".join(lines)
