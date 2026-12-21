import json
import math
from pathlib import Path
from typing import Any
import pydeck as pdk
from pydeck.types import String

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_ATTRACTIONS_JSON_PATH = PROJECT_ROOT / "data" / "raw" / "attractions.json"

CORE_LAYER_ID = "attractions-core-layer"
GLOW_LAYER_ID = "attractions-glow-layer"
TEXT_LAYER_ID = "attractions-rank-text-layer"

MIN_MAP_ZOOM = 7.1
MAX_MAP_ZOOM = 13.8
SINGLE_POINT_ZOOM = 13.4
TAIWAN_CENTER_LAT = 23.6978
TAIWAN_CENTER_LON = 120.9605

TOP_RANK_FILL_COLOR = [255, 196, 0, 242]
TOP_RANK_LINE_COLOR = [255, 248, 210, 255]
TOP_RANK_GLOW_COLOR = [255, 196, 0, 82]
TOP_RANK_TEXT_COLOR = [255, 218, 56, 255]
TOP_RANK_BG_COLOR = [10, 16, 24, 226]
TOP_RANK_BORDER_COLOR = [255, 196, 0, 210]

OTHER_RANK_FILL_COLOR = [0, 240, 255, 228]
OTHER_RANK_LINE_COLOR = [228, 254, 255, 255]
OTHER_RANK_GLOW_COLOR = [0, 240, 255, 74]
OTHER_RANK_TEXT_COLOR = [232, 254, 255, 255]
OTHER_RANK_BG_COLOR = [3, 14, 24, 220]
OTHER_RANK_BORDER_COLOR = [0, 240, 255, 175]


def load_street_address_map(raw_json_path: Path | str | None = None) -> dict[str, str]:
    target_path = Path(raw_json_path) if raw_json_path is not None else RAW_ATTRACTIONS_JSON_PATH
    if not target_path.exists():
        return {}
    try:
        raw_records = json.loads(target_path.read_text(encoding="utf-8"))
    except Exception:
        return {}

    if not isinstance(raw_records, list):
        return {}

    address_map: dict[str, str] = {}
    for rec in raw_records:
        if not isinstance(rec, dict):
            continue
        attr_id = str(rec.get("AttractionID") or "").strip()
        postal = rec.get("PostalAddress")
        if not attr_id or not isinstance(postal, dict):
            continue
        street = " ".join(str(postal.get("StreetAddress") or "").split())
        if street:
            address_map[attr_id] = street
    return address_map


def format_attraction_address(
    item: dict[str, Any],
    address_map: dict[str, str] | None = None,
) -> str:
    city = str(item.get("city") or "").strip()
    town = str(item.get("town") or "").strip()
    base_loc = f"{city} {town}".strip()
    attr_id = str(item.get("id") or "").strip()
    street = str((address_map or {}).get(attr_id) or item.get("address") or "").strip()

    if street:
        if city and street.startswith(city):
            return street
        if town and street.startswith(town):
            return f"{city} {street}".strip()
        return f"{base_loc} {street}".strip()

    lat_raw = item.get("latitude")
    lon_raw = item.get("longitude")
    if lat_raw is not None and lon_raw is not None:
        lat_val = float(lat_raw)
        lon_val = float(lon_raw)
        if not math.isnan(lat_val) and not math.isnan(lon_val):
            coord_text = f"無門牌地址（座標：{lat_val:.5f}, {lon_val:.5f}）"
            return f"{base_loc}｜{coord_text}" if base_loc else coord_text

    return base_loc or "未提供"


def resolve_map_selection(
    selection_event: Any,
    map_context: tuple[Any, ...],
    handled_token: str | None,
) -> tuple[int | None, str | None]:
    if selection_event is None:
        return None, None

    selection = getattr(selection_event, "selection", None)
    if selection is None and isinstance(selection_event, dict):
        selection = selection_event.get("selection")
    if selection is None:
        return None, None

    objects = getattr(selection, "objects", None)
    if objects is None and isinstance(selection, dict):
        objects = selection.get("objects")
    if not isinstance(objects, dict):
        return None, None

    selected_list = objects.get(CORE_LAYER_ID) or []
    if not selected_list or not isinstance(selected_list[0], dict):
        return None, None

    picked = selected_list[0]
    rank_raw = picked.get("rank")
    if rank_raw is None:
        return None, handled_token

    rank_int = int(rank_raw)
    attr_id = str(picked.get("id") or "").strip()
    current_token = "|".join(str(part) for part in (*map_context, rank_int, attr_id))

    if current_token == handled_token:
        return None, handled_token
    return rank_int, current_token


def prepare_map_points(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    points: list[dict[str, Any]] = []
    for rank, item in enumerate(results, start=1):
        lat_raw = item.get("latitude")
        lon_raw = item.get("longitude")
        if lat_raw is None or lon_raw is None:
            continue

        lat_val = float(lat_raw)
        lon_val = float(lon_raw)
        if math.isnan(lat_val) or math.isnan(lon_val):
            continue

        attr_id = str(item.get("id") or "").strip()
        name_text = str(item.get("name") or "").strip() or "未命名景點"
        city_text = str(item.get("city") or "").strip()
        town_text = str(item.get("town") or "").strip()
        location_text = f"{city_text} {town_text}".strip() or "未提供"

        sim_raw = item.get("similarity")
        if sim_raw is not None:
            sim_float = float(sim_raw)
            sim_label = f"{sim_float * 100.0:.2f}% ({sim_float:.4f})"
        else:
            sim_label = "未提供"

        is_top_rank = rank == 1
        points.append(
            {
                "id": attr_id,
                "rank": rank,
                "rank_label": f"#{rank}",
                "name": name_text,
                "location": location_text,
                "similarity_label": sim_label,
                "latitude": lat_val,
                "longitude": lon_val,
                "fill_color": TOP_RANK_FILL_COLOR if is_top_rank else OTHER_RANK_FILL_COLOR,
                "line_color": TOP_RANK_LINE_COLOR if is_top_rank else OTHER_RANK_LINE_COLOR,
                "glow_color": TOP_RANK_GLOW_COLOR if is_top_rank else OTHER_RANK_GLOW_COLOR,
                "glow_radius": 26 if is_top_rank else 20,
                "core_radius": 13 if is_top_rank else 10,
                "text_color": TOP_RANK_TEXT_COLOR if is_top_rank else OTHER_RANK_TEXT_COLOR,
                "text_size": 17 if is_top_rank else 15,
                "text_bg_color": TOP_RANK_BG_COLOR if is_top_rank else OTHER_RANK_BG_COLOR,
                "text_border_color": TOP_RANK_BORDER_COLOR if is_top_rank else OTHER_RANK_BORDER_COLOR,
            }
        )
    return points


def compute_map_view_state(points: list[dict[str, Any]]) -> pdk.ViewState:
    if not points:
        return pdk.ViewState(
            latitude=TAIWAN_CENTER_LAT,
            longitude=TAIWAN_CENTER_LON,
            zoom=7.6,
            pitch=0,
        )

    lats = [float(pt["latitude"]) for pt in points]
    lons = [float(pt["longitude"]) for pt in points]
    min_lat, max_lat = min(lats), max(lats)
    min_lon, max_lon = min(lons), max(lons)

    center_lat = (min_lat + max_lat) / 2.0
    center_lon = (min_lon + max_lon) / 2.0

    if len(points) == 1:
        return pdk.ViewState(
            latitude=round(center_lat, 6),
            longitude=round(center_lon, 6),
            zoom=SINGLE_POINT_ZOOM,
            pitch=0,
        )

    lat_span = max_lat - min_lat
    lon_span = max_lon - min_lon

    if lat_span <= 0.006 and lon_span <= 0.006:
        zoom_val = SINGLE_POINT_ZOOM
    else:
        lat_zoom = math.log2(720.0 / lat_span) if lat_span > 0.006 else SINGLE_POINT_ZOOM
        lon_zoom = math.log2(630.0 / lon_span) if lon_span > 0.006 else SINGLE_POINT_ZOOM
        raw_zoom = min(lat_zoom, lon_zoom)
        zoom_val = max(MIN_MAP_ZOOM, min(MAX_MAP_ZOOM, round(raw_zoom, 2)))

    return pdk.ViewState(
        latitude=round(center_lat, 6),
        longitude=round(center_lon, 6),
        zoom=zoom_val,
        pitch=0,
    )


def build_attractions_deck(points: list[dict[str, Any]]) -> pdk.Deck:
    view_state = compute_map_view_state(points)

    glow_layer = pdk.Layer(
        "ScatterplotLayer",
        id=GLOW_LAYER_ID,
        data=points,
        get_position="[longitude, latitude]",
        get_fill_color="glow_color",
        get_radius="glow_radius",
        radius_units=String("pixels"),
        radius_min_pixels=18,
        radius_max_pixels=32,
        stroked=False,
        filled=True,
        pickable=False,
    )

    core_layer = pdk.Layer(
        "ScatterplotLayer",
        id=CORE_LAYER_ID,
        data=points,
        get_position="[longitude, latitude]",
        get_fill_color="fill_color",
        get_line_color="line_color",
        get_radius="core_radius",
        radius_units=String("pixels"),
        radius_min_pixels=9,
        radius_max_pixels=16,
        stroked=True,
        filled=True,
        line_width_units=String("pixels"),
        line_width_min_pixels=2,
        pickable=True,
        auto_highlight=True,
        highlight_color=[255, 255, 255, 255],
    )

    rank_text_layer = pdk.Layer(
        "TextLayer",
        id=TEXT_LAYER_ID,
        data=points,
        get_position="[longitude, latitude]",
        get_text="rank_label",
        get_color="text_color",
        get_size="text_size",
        size_units=String("pixels"),
        get_text_anchor=String("start"),
        get_alignment_baseline=String("center"),
        get_pixel_offset=[15, 0],
        font_weight=700,
        font_settings={"sdf": True},
        outline_width=3,
        outline_color=[2, 8, 15, 245],
        background=True,
        background_padding=[5, 2],
        get_background_color="text_bg_color",
        get_border_color="text_border_color",
        get_border_width=1,
        pickable=False,
    )

    tooltip_spec = {
        "html": (
            "<div style='font-family: \"Noto Sans TC\", sans-serif; font-size: 15px; "
            "line-height: 1.6; padding: 4px 8px;'>"
            "<div style='color: #00F0FF; font-weight: 700;'>"
            "#{rank}｜{name}｜{location}｜相似度 {similarity_label}"
            "</div>"
            "</div>"
        ),
        "style": {
            "backgroundColor": "rgba(3, 12, 22, 0.96)",
            "color": "#EAFBFF",
            "border": "1px solid #00F0FF",
            "borderRadius": "6px",
            "boxShadow": "0 0 16px rgba(0, 240, 255, 0.42)",
        },
    }

    return pdk.Deck(
        map_style=None,
        initial_view_state=view_state,
        layers=[glow_layer, core_layer, rank_text_layer],
        tooltip=tooltip_spec,
    )
