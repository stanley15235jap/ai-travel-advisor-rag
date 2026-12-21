from datetime import datetime
import sys
import time
from typing import Any
from sentence_transformers import SentenceTransformer
from sqlalchemy.engine import Engine
import streamlit as st

import src.admin_sync as admin_sync
from src.db import get_admin_sync_passcode, get_shared_engine
from src.itinerary_export import TAIPEI_TZ, build_google_maps_url, build_itinerary_markdown
from src.map_builder import (
    build_attractions_deck,
    format_attraction_address,
    load_street_address_map,
    prepare_map_points,
    resolve_map_selection,
)
import src.query_logger as query_logger
import src.rag_advisor as rag_advisor
from src.semantic_search import (
    get_cached_embedding_model,
    list_available_cities,
    search_attractions,
)

ALL_CITIES_OPTION = "不限縣市"

EXAMPLE_QUERIES: tuple[tuple[str, str, str], ...] = (
    ("example_seaview", "想找海景放鬆的地方", ALL_CITIES_OPTION),
    ("example_forest", "適合親子同樂的森林步道", ALL_CITIES_OPTION),
    ("example_sunset", "看夕陽吹海風、不用開車", "新北市"),
)

HUD_STYLESHEET = """<style>
@keyframes hudRotateCw {
    0% { transform: rotate(0deg); }
    100% { transform: rotate(360deg); }
}
@keyframes hudRotateCcw {
    0% { transform: rotate(360deg); }
    100% { transform: rotate(0deg); }
}
@keyframes hudPulseGlow {
    0%, 100% {
        box-shadow: 0 0 14px rgba(0, 240, 255, 0.16), inset 0 0 10px rgba(0, 240, 255, 0.05);
        border-color: rgba(0, 240, 255, 0.48);
    }
    50% {
        box-shadow: 0 0 26px rgba(0, 240, 255, 0.36), inset 0 0 16px rgba(0, 240, 255, 0.12);
        border-color: rgba(0, 255, 255, 0.85);
    }
}
@keyframes hudLedBlink {
    0%, 100% { opacity: 1; box-shadow: 0 0 10px #00F0FF, 0 0 20px #00F0FF; }
    50% { opacity: 0.45; box-shadow: 0 0 4px #00F0FF; }
}
@keyframes hudFadeInUp {
    0% {
        opacity: 0;
        transform: translateY(14px);
    }
    100% {
        opacity: 1;
        transform: translateY(0);
    }
}

.stApp {
    background-color: #03080F;
    background-image:
        radial-gradient(ellipse at 50% 0%, rgba(0, 240, 255, 0.11) 0%, transparent 62%),
        linear-gradient(rgba(0, 240, 255, 0.03) 1px, transparent 1px),
        linear-gradient(90deg, rgba(0, 240, 255, 0.03) 1px, transparent 1px);
    background-size: 100% 100%, 38px 38px, 38px 38px;
}

.stApp [data-testid="stMarkdownContainer"] p,
.stApp [data-testid="stMarkdownContainer"] li {
    font-size: 17px !important;
    line-height: 1.65 !important;
    color: #E6F9FF;
}

.st-key-hud_rag_panel [data-testid="stMarkdownContainer"] h3 {
    font-size: 1.35rem !important;
    line-height: 1.48 !important;
    color: #00F0FF;
    margin-top: 0.85rem;
    margin-bottom: 0.45rem;
}

[class*="st-key-hud_card_"] [data-testid="stMarkdownContainer"] h4 {
    font-size: 1.18rem !important;
    line-height: 1.45 !important;
    margin-bottom: 0.15rem !important;
    color: #F0FCFF;
}

section[data-testid="stSidebar"] label p,
section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
    font-size: 16.5px !important;
    line-height: 1.65 !important;
}

.hud-banner {
    position: relative;
    display: flex;
    align-items: center;
    gap: 20px;
    padding: 18px 22px;
    margin-bottom: 10px;
    background: linear-gradient(135deg, rgba(4, 16, 28, 0.94), rgba(2, 8, 15, 0.96));
    border: 1px solid rgba(0, 240, 255, 0.42);
    border-radius: 6px;
    box-shadow: 0 0 24px rgba(0, 240, 255, 0.16), inset 0 1px 0 rgba(0, 240, 255, 0.28);
    overflow: hidden;
}
.hud-bracket {
    position: absolute;
    width: 14px;
    height: 14px;
    border-color: #00F0FF;
    border-style: solid;
    pointer-events: none;
}
.hud-bracket.tl { top: 4px; left: 4px; border-width: 2px 0 0 2px; }
.hud-bracket.tr { top: 4px; right: 4px; border-width: 2px 2px 0 0; }
.hud-bracket.bl { bottom: 4px; left: 4px; border-width: 0 0 2px 2px; }
.hud-bracket.br { bottom: 4px; right: 4px; border-width: 0 2px 2px 0; }

.hud-radar-wrap {
    flex-shrink: 0;
    width: 76px;
    height: 76px;
    display: flex;
    align-items: center;
    justify-content: center;
}
.hud-ring-outer {
    transform-origin: 48px 48px;
    animation: hudRotateCw 20s linear infinite;
}
.hud-ring-inner {
    transform-origin: 48px 48px;
    animation: hudRotateCcw 13s linear infinite;
}

.hud-telemetry {
    display: flex;
    flex-direction: column;
    gap: 10px;
    flex: 1;
    min-width: 0;
}
.hud-status-line {
    display: flex;
    align-items: center;
    gap: 10px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.86rem;
    letter-spacing: 0.12em;
    color: #00F0FF;
    text-transform: uppercase;
}
.hud-status-dot {
    width: 9px;
    height: 9px;
    border-radius: 50%;
    background: #00FFFF;
    animation: hudLedBlink 2.2s ease-in-out infinite;
}
.hud-badges {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
}
.hud-badge {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.8rem;
    letter-spacing: 0.06em;
    padding: 4px 11px;
    color: #CFFAFF;
    background: rgba(0, 240, 255, 0.12);
    border: 1px solid rgba(0, 240, 255, 0.42);
    border-radius: 4px;
}
.hud-spec-list {
    margin-top: 6px;
    padding: 12px 16px;
    background: rgba(5, 17, 29, 0.85);
    border: 1px solid rgba(0, 240, 255, 0.24);
    border-radius: 6px;
    font-size: 16px;
    line-height: 1.65;
    color: #DDF8FF;
}

.st-key-hud_status_btn button,
[class*="st-key-detail_btn_"] button {
    background: rgba(5, 22, 36, 0.88) !important;
    color: #00F0FF !important;
    border: 1px solid rgba(0, 240, 255, 0.52) !important;
    font-size: 15.5px !important;
    font-weight: 500 !important;
    box-shadow: 0 0 12px rgba(0, 240, 255, 0.15);
    transition: all 0.22s ease !important;
}
.st-key-hud_status_btn button:hover,
[class*="st-key-detail_btn_"] button:hover {
    background: rgba(0, 74, 98, 0.65) !important;
    color: #FFFFFF !important;
    border-color: #00FFFF !important;
    box-shadow: 0 0 20px rgba(0, 240, 255, 0.52);
    transform: translateY(-1px);
}

.st-key-hud_search_bar {
    background: linear-gradient(145deg, rgba(6, 19, 32, 0.88), rgba(3, 10, 18, 0.92));
    border: 1px solid rgba(0, 240, 255, 0.42) !important;
    border-top: 2px solid #00F0FF !important;
    box-shadow: 0 0 20px rgba(0, 240, 255, 0.12), inset 0 0 12px rgba(0, 240, 255, 0.04);
    backdrop-filter: blur(10px);
}

.st-key-query_input label p {
    font-size: 16.5px !important;
    line-height: 1.6 !important;
}
.st-key-query_input input,
.st-key-admin_passcode_input input {
    background-color: rgba(6, 20, 34, 0.92) !important;
    color: #EEFCFF !important;
    font-size: 17px !important;
    line-height: 1.65 !important;
    border: 1px solid rgba(0, 240, 255, 0.45) !important;
    transition: border-color 0.2s ease, box-shadow 0.2s ease;
}
.st-key-query_input input:focus,
.st-key-admin_passcode_input input:focus {
    border-color: #00FFFF !important;
    box-shadow: 0 0 12px rgba(0, 240, 255, 0.38) !important;
}

.st-key-city_filter [data-baseweb="select"] > div {
    background-color: rgba(6, 20, 34, 0.92) !important;
    color: #EEFCFF !important;
    font-size: 16.5px !important;
    border-color: rgba(0, 240, 255, 0.42) !important;
}

.st-key-search_btn button,
.st-key-admin_sync_btn button:not(:disabled),
.st-key-close_hud_dialog_btn button,
.st-key-close_attraction_dialog_btn button,
.st-key-download_itinerary_btn button {
    background: linear-gradient(135deg, rgba(0, 82, 108, 0.90), rgba(4, 26, 42, 0.96)) !important;
    color: #EEFCFF !important;
    border: 1px solid #00F0FF !important;
    font-size: 16.5px !important;
    font-weight: 600 !important;
    letter-spacing: 0.05em;
    box-shadow: 0 0 14px rgba(0, 240, 255, 0.28);
    transition: all 0.22s ease !important;
}
.st-key-search_btn button:hover,
.st-key-admin_sync_btn button:not(:disabled):hover,
.st-key-close_hud_dialog_btn button:hover,
.st-key-close_attraction_dialog_btn button:hover,
.st-key-download_itinerary_btn button:hover {
    background: linear-gradient(135deg, rgba(0, 128, 162, 0.96), rgba(6, 44, 68, 0.98)) !important;
    color: #FFFFFF !important;
    border-color: #00FFFF !important;
    box-shadow: 0 0 24px rgba(0, 240, 255, 0.65), inset 0 0 12px rgba(0, 240, 255, 0.24);
    transform: translateY(-1px);
}

[class*="st-key-example_"] button {
    background: rgba(6, 20, 33, 0.86) !important;
    color: #DDF8FF !important;
    font-size: 16.5px !important;
    line-height: 1.65 !important;
    border: 1px solid rgba(0, 240, 255, 0.34) !important;
    transition: all 0.22s ease !important;
}
[class*="st-key-example_"] button p {
    font-size: 16.5px !important;
    line-height: 1.65 !important;
}
[class*="st-key-example_"] button:hover {
    background: rgba(0, 68, 92, 0.52) !important;
    color: #FFFFFF !important;
    border-color: #00F0FF !important;
    box-shadow: 0 0 16px rgba(0, 240, 255, 0.42);
    transform: translateX(3px);
}

[class*="st-key-gmap_btn_"] a,
.st-key-dialog_gmap_btn a {
    background: rgba(5, 22, 36, 0.88) !important;
    color: #00F0FF !important;
    border: 1px solid rgba(0, 240, 255, 0.48) !important;
    font-size: 15.5px !important;
    transition: all 0.22s ease !important;
}
[class*="st-key-gmap_btn_"] a:hover,
.st-key-dialog_gmap_btn a:hover {
    background: rgba(0, 74, 98, 0.65) !important;
    color: #FFFFFF !important;
    border-color: #00FFFF !important;
    box-shadow: 0 0 16px rgba(0, 240, 255, 0.45);
}

.st-key-hud_kpi_1,
.st-key-hud_kpi_2,
.st-key-hud_kpi_3 {
    background: linear-gradient(150deg, rgba(6, 21, 35, 0.88), rgba(3, 11, 20, 0.92));
    border: 1px solid rgba(0, 240, 255, 0.36) !important;
    border-top: 2px solid #00F0FF !important;
    box-shadow: 0 0 16px rgba(0, 240, 255, 0.10);
    backdrop-filter: blur(8px);
    animation: hudFadeInUp 0.42s cubic-bezier(0.16, 1, 0.3, 1) both;
}

.st-key-hud_rag_panel {
    background: linear-gradient(160deg, rgba(5, 22, 37, 0.88), rgba(3, 11, 21, 0.93));
    border: 1px solid rgba(0, 240, 255, 0.55) !important;
    border-top: 2px solid #00FFFF !important;
    backdrop-filter: blur(12px);
    animation: hudFadeInUp 0.48s cubic-bezier(0.16, 1, 0.3, 1) both, hudPulseGlow 3.6s ease-in-out infinite;
}

.st-key-hud_map_panel {
    background: rgba(4, 15, 26, 0.86);
    border: 1px solid rgba(0, 240, 255, 0.38) !important;
    border-top: 2px solid #00F0FF !important;
    box-shadow: 0 0 18px rgba(0, 240, 255, 0.10);
    animation: hudFadeInUp 0.52s cubic-bezier(0.16, 1, 0.3, 1) both;
}

.st-key-hud_list_scroll {
    background: rgba(3, 12, 21, 0.76);
    border: 1px solid rgba(0, 240, 255, 0.38) !important;
    border-top: 2px solid #00F0FF !important;
    box-shadow: 0 0 18px rgba(0, 240, 255, 0.08);
    animation: hudFadeInUp 0.52s cubic-bezier(0.16, 1, 0.3, 1) both;
}

.st-key-hud_detail_dialog_body {
    background: linear-gradient(160deg, rgba(5, 20, 34, 0.92), rgba(3, 11, 20, 0.96));
    border: 1px solid rgba(0, 240, 255, 0.42) !important;
    border-left: 3px solid #00F0FF !important;
}

[class*="st-key-hud_card_"] {
    background: linear-gradient(155deg, rgba(6, 19, 31, 0.88), rgba(3, 10, 18, 0.93));
    border: 1px solid rgba(0, 240, 255, 0.28) !important;
    border-left: 3px solid #00F0FF !important;
    box-shadow: 0 4px 18px rgba(0, 0, 0, 0.42), 0 0 10px rgba(0, 240, 255, 0.05);
    backdrop-filter: blur(10px);
    animation: hudFadeInUp 0.52s cubic-bezier(0.16, 1, 0.3, 1) both;
    transition: transform 0.22s ease, box-shadow 0.22s ease, border-color 0.22s ease;
}
[class*="st-key-hud_card_"]:hover {
    border-color: rgba(0, 255, 255, 0.68) !important;
    box-shadow: 0 6px 24px rgba(0, 240, 255, 0.18);
    transform: translateY(-2px);
}

@media (prefers-reduced-motion: reduce) {
    .hud-ring-outer,
    .hud-ring-inner,
    .hud-status-dot,
    .st-key-hud_kpi_1,
    .st-key-hud_kpi_2,
    .st-key-hud_kpi_3,
    .st-key-hud_rag_panel,
    .st-key-hud_map_panel,
    .st-key-hud_list_scroll,
    [class*="st-key-hud_card_"] {
        animation: none !important;
        transition: none !important;
    }
}
</style>"""

HUD_DIALOG_CONTENT = """<div>
    <div class="hud-banner">
        <span class="hud-bracket tl"></span>
        <span class="hud-bracket tr"></span>
        <span class="hud-bracket bl"></span>
        <span class="hud-bracket br"></span>
        <div class="hud-radar-wrap" aria-hidden="true">
            <svg width="76" height="76" viewBox="0 0 96 96" fill="none" xmlns="http://www.w3.org/2000/svg">
                <circle cx="48" cy="48" r="42" stroke="rgba(0,240,255,0.22)" stroke-width="1"/>
                <g class="hud-ring-outer">
                    <circle cx="48" cy="48" r="38" stroke="#00F0FF" stroke-width="1.8" stroke-dasharray="32 14 12 14"/>
                </g>
                <g class="hud-ring-inner">
                    <circle cx="48" cy="48" r="26" stroke="#00FFFF" stroke-width="1.5" stroke-dasharray="18 10"/>
                </g>
                <circle cx="48" cy="48" r="13" stroke="rgba(0,240,255,0.48)" stroke-width="1"/>
                <line x1="48" y1="6" x2="48" y2="20" stroke="rgba(0,240,255,0.55)" stroke-width="1.2"/>
                <line x1="48" y1="76" x2="48" y2="90" stroke="rgba(0,240,255,0.55)" stroke-width="1.2"/>
                <line x1="6" y1="48" x2="20" y2="48" stroke="rgba(0,240,255,0.55)" stroke-width="1.2"/>
                <line x1="76" y1="48" x2="90" y2="48" stroke="rgba(0,240,255,0.55)" stroke-width="1.2"/>
                <circle cx="48" cy="48" r="4" fill="#00FFFF"/>
            </svg>
        </div>
        <div class="hud-telemetry">
            <div class="hud-status-line">
                <span class="hud-status-dot"></span>
                <span>SYSTEM ONLINE // TACTICAL TOURISM INTELLIGENCE HUD</span>
            </div>
            <div class="hud-badges">
                <span class="hud-badge">PGVECTOR HNSW 384D</span>
                <span class="hud-badge">GEMINI 3.5 FLASH RAG</span>
                <span class="hud-badge">TDX 5,946 ATTRACTIONS</span>
                <span class="hud-badge">QUERY_LOGS TELEMETRY</span>
            </div>
        </div>
    </div>
    <div class="hud-spec-list">
        <div><strong>向量檢索引擎</strong>：PostgreSQL 16 + pgvector HNSW 餘弦相似度索引（384 維多語系向量）</div>
        <div><strong>生成式顧問模型</strong>：Google Gemini 3.5 Flash（嚴格依據 TDX 開放資料防幻覺生成）</div>
        <div><strong>觀光資料規模</strong>：全台灣 22 縣市共 5,946 筆清洗後觀光景點</div>
        <div><strong>行為分析遙測</strong>：即時記錄檢索條件、耗時與狀態至 <code>query_logs</code> 與 <code>vw_query_logs_bi</code></div>
    </div>
</div>"""


@st.cache_resource(max_entries=1)
def get_app_resources() -> tuple[SentenceTransformer, Engine]:
    return get_cached_embedding_model(), get_shared_engine()


@st.cache_data(ttl=3600, max_entries=1, show_spinner=False)
def load_city_options() -> list[str]:
    _, engine = get_app_resources()
    return [ALL_CITIES_OPTION, *list_available_cities(engine=engine)]


@st.cache_data(ttl=3600, max_entries=1, show_spinner=False)
def load_cached_address_map() -> dict[str, str]:
    return load_street_address_map()


@st.cache_data(ttl=600, max_entries=32, show_spinner=False)
def fetch_cached_rag_advice(
    query: str,
    city_key: str,
    top_k: int,
    _attractions: list[dict[str, Any]],
    _miss_tracker: dict[str, bool],
) -> tuple[str, float, str]:
    _miss_tracker["api_called"] = True
    prompt = rag_advisor.build_rag_prompt(query=query, attractions=_attractions)
    gen_start = time.perf_counter()
    answer, used_model = rag_advisor.call_gemini_generate(prompt=prompt)
    gen_ms = (time.perf_counter() - gen_start) * 1000.0
    return answer, round(gen_ms, 2), used_model


def format_field_value(value: Any) -> str:
    if value is None:
        return "未提供"
    cleaned = str(value).strip()
    return cleaned if cleaned else "未提供"


def apply_example_query(query_text: str, preset_city: str) -> None:
    st.session_state["query_input"] = query_text
    st.session_state["active_query"] = query_text
    st.session_state["city_filter"] = preset_city
    st.session_state["validation_warning"] = ""
    st.session_state["last_logged_signature"] = None
    st.session_state["handled_map_selection_token"] = None


def submit_manual_query(show_empty_warning: bool = True) -> None:
    raw_query = str(st.session_state.get("query_input", "")).strip()
    if not raw_query:
        if show_empty_warning:
            st.session_state["validation_warning"] = "請先輸入旅遊需求描述後再點擊開始推薦。"
            st.session_state["active_query"] = ""
        return
    st.session_state["active_query"] = raw_query
    st.session_state["validation_warning"] = ""
    st.session_state["handled_map_selection_token"] = None


def trigger_admin_sync() -> None:
    configured_passcode = get_admin_sync_passcode()
    entered_passcode = str(st.session_state.get("admin_passcode_input", ""))
    if not admin_sync.verify_admin_passcode(entered_passcode, configured_passcode):
        st.session_state["pending_admin_sync"] = False
        return
    st.session_state["query_input"] = ""
    st.session_state["active_query"] = ""
    st.session_state["city_filter"] = ALL_CITIES_OPTION
    st.session_state["top_k_slider"] = 5
    st.session_state["validation_warning"] = ""
    st.session_state["last_logged_signature"] = None
    st.session_state["handled_map_selection_token"] = None
    st.session_state["pending_admin_sync"] = True


@st.dialog(
    "系統規格與即時遙測狀態",
    width="medium",
    dismissible=True,
    icon=":material/radar:",
)
def show_system_hud_dialog() -> None:
    st.html(HUD_DIALOG_CONTENT)
    with st.container(horizontal=True, horizontal_alignment="right"):
        if st.button(
            "關閉",
            key="close_hud_dialog_btn",
            icon=":material/close:",
            type="primary",
        ):
            st.rerun()


@st.dialog(
    "景點詳細參考資料",
    width="large",
    dismissible=True,
    icon=":material/place:",
)
def show_attraction_detail_dialog(
    item: dict[str, Any],
    rank: int,
    address_text: str,
) -> None:
    sim_float = float(item.get("similarity") or 0.0)
    sim_pct = sim_float * 100.0
    name_text = format_field_value(item.get("name"))

    st.markdown(f"### #{rank}｜{name_text}")
    st.markdown(
        f"**向量檢索排名**：第 {rank} 名　｜　**向量相似度**：**{sim_pct:.2f}% ({sim_float:.4f})**"
    )
    st.markdown(f"**縣市鄉鎮與地址**：{address_text}")

    with st.container(border=True, key="hud_detail_dialog_body"):
        st.markdown(f"**完整景點介紹**：{format_field_value(item.get('description'))}")
        st.markdown(f"**主題標籤**：{format_field_value(item.get('tags'))}")
        st.markdown(f"**開放時間**：{format_field_value(item.get('service_time'))}")
        st.markdown(f"**門票收費**：{format_field_value(item.get('fee_info'))}")
        st.markdown(f"**交通資訊**：{format_field_value(item.get('traffic_info'))}")
        st.markdown(f"**停車資訊**：{format_field_value(item.get('parking_info'))}")
        website_val = format_field_value(item.get("website_url"))
        if website_val == "未提供":
            st.markdown("**官方網站**：未提供")
        else:
            st.markdown(f"**官方網站**：[{website_val}]({website_val})")

    nav_col, close_col = st.columns([1.4, 1.0], gap="small")
    nav_col.link_button(
        "開啟 Google Maps 導航",
        url=build_google_maps_url(item),
        key="dialog_gmap_btn",
        icon=":material/directions:",
        width="stretch",
        help=f"於新分頁開啟前往「{name_text}」的 Google Maps 路線規劃",
    )
    if close_col.button(
        "關閉",
        key="close_attraction_dialog_btn",
        icon=":material/close:",
        type="primary",
        width="stretch",
    ):
        st.rerun()


st.set_page_config(
    page_title="AI 旅遊顧問與觀光分析平台",
    layout="wide",
)

st.html(HUD_STYLESHEET)

DEFAULT_STATE: dict[str, Any] = {
    "query_input": "",
    "active_query": "",
    "city_filter": ALL_CITIES_OPTION,
    "top_k_slider": 5,
    "enable_rag": True,
    "validation_warning": "",
    "last_logged_signature": None,
    "handled_map_selection_token": None,
    "admin_passcode_input": "",
    "pending_admin_sync": False,
}
for state_key, default_val in DEFAULT_STATE.items():
    if state_key not in st.session_state:
        st.session_state[state_key] = default_val

model, engine = get_app_resources()
db_readiness = admin_sync.check_database_readiness(engine)
if db_readiness.is_ready:
    try:
        city_options = load_city_options()
    except Exception:
        city_options = [ALL_CITIES_OPTION]
else:
    city_options = [ALL_CITIES_OPTION]

if st.session_state.get("city_filter") not in city_options:
    st.session_state["city_filter"] = ALL_CITIES_OPTION

sync_unlocked = False

with st.sidebar:
    st.header("檢索與顧問設定")
    enable_rag = st.checkbox(
        "啟用 AI 旅遊顧問建議 (RAG)",
        key="enable_rag",
    )
    selected_city = st.selectbox(
        "縣市篩選",
        options=city_options,
        key="city_filter",
    )
    top_k = st.slider(
        "推薦景點數量（Top K）",
        min_value=1,
        max_value=10,
        key="top_k_slider",
    )
    st.divider()
    st.subheader("範例旅遊需求")
    for btn_key, sample_query, sample_city in EXAMPLE_QUERIES:
        btn_label = (
            f"{sample_query}（{sample_city}）"
            if sample_city != ALL_CITIES_OPTION
            else sample_query
        )
        st.button(
            btn_label,
            key=btn_key,
            icon=":material/travel_explore:",
            width="stretch",
            on_click=apply_example_query,
            args=(sample_query, sample_city),
        )
    st.divider()
    with st.expander(
        "資料同步管理（Admin）",
        expanded=False,
        icon=":material/admin_panel_settings:",
    ):
        st.caption(
            "完整首次同步（含 TDX 限流等待與 5,946 筆向量編碼）約需 7 至 8 分鐘；"
            "面對空白新資料庫亦可一鍵自動建置所有資料表、檢視表與索引。"
        )
        configured_passcode = get_admin_sync_passcode()
        if not configured_passcode:
            st.warning(
                "系統尚未設定 ADMIN_SYNC_PASSCODE（請於 .env 或雲端 Secrets 設定），目前已停用同步按鈕。",
                title="未設定管理員密碼",
            )
            sync_unlocked = False
        else:
            entered_passcode = st.text_input(
                "管理員同步密碼",
                type="password",
                key="admin_passcode_input",
                placeholder="請輸入密碼解鎖同步按鈕",
            )
            sync_unlocked = admin_sync.verify_admin_passcode(
                entered_passcode,
                configured_passcode,
            )
            if entered_passcode and not sync_unlocked:
                st.caption("密碼尚未吻合，同步按鈕維持鎖定狀態。")

        st.button(
            "從 TDX 同步景點與向量資料至資料庫",
            key="admin_sync_btn",
            type="primary",
            icon=":material/sync:",
            width="stretch",
            disabled=not sync_unlocked,
            on_click=trigger_admin_sync,
        )

hud_dialog_opened = False
title_col, status_col = st.columns([4.6, 1.4], vertical_alignment="center")
with title_col:
    st.title("AI 旅遊顧問與觀光分析平台")
with status_col:
    if st.button(
        "系統規格與狀態",
        key="hud_status_btn",
        icon=":material/radar:",
        width="stretch",
    ):
        show_system_hud_dialog()
        hud_dialog_opened = True

st.caption("整合 pgvector 語意檢索、Gemini RAG 旅遊顧問建議與 PostgreSQL 行為分析遙測，所有建議均嚴格依據 TDX 開放觀光資料生成。")

with st.container(border=True, key="hud_search_bar"):
    col_input, col_btn = st.columns([5, 1], vertical_alignment="bottom")
    col_input.text_input(
        "輸入自然語言旅遊需求",
        key="query_input",
        placeholder="例如：想找海景放鬆的地方，不開車怎麼去？（按 Enter 即可搜尋）",
        on_change=submit_manual_query,
        args=(False,),
    )
    col_btn.button(
        "開始推薦",
        key="search_btn",
        type="primary",
        icon=":material/search:",
        width="stretch",
        on_click=submit_manual_query,
    )

sync_slot = st.empty()
results_slot = st.empty()

admin_sync_executed = False
if bool(st.session_state.get("pending_admin_sync")) and sync_unlocked:
    st.session_state["pending_admin_sync"] = False
    admin_sync_executed = True
    results_slot.empty()
    with sync_slot.container():
        progress_bar = st.progress(0.0, text="準備執行資料庫檢查與 TDX 同步...")
        with st.status("正在執行資料庫結構檢查與 TDX 景點向量同步...", expanded=True) as sync_status:
            time.sleep(0.05)
            try:
                summary = admin_sync.run_full_sync_pipeline(
                    engine=engine,
                    model=model,
                    log_callback=lambda msg: sync_status.markdown(msg),
                    progress_callback=lambda ratio, label: progress_bar.progress(ratio, text=label),
                )
                st.cache_data.clear()
                db_readiness = admin_sync.check_database_readiness(engine)
                created_cnt = sum(1 for s in summary.schema_objects if s.action == admin_sync.ACTION_CREATED)
                existing_cnt = sum(1 for s in summary.schema_objects if s.action == admin_sync.ACTION_EXISTING)
                sync_status.update(
                    label=f"資料庫建置與 TDX 向量同步完成（總耗時 {summary.elapsed_seconds:.2f} 秒）",
                    state="complete",
                    expanded=True,
                )
                st.success(
                    f"同步完成！TDX 下載 {summary.downloaded_count:,} 筆、寫入 {summary.upserted_count:,} 筆、"
                    f"新增向量化 {summary.newly_embedded_count:,} 筆（目前資料庫共 {summary.total_in_db:,} 筆）；"
                    f"結構物件本次新建 {created_cnt} 項、已存在 {existing_cnt} 項，總耗時 {summary.elapsed_seconds:.2f} 秒。",
                    title="資料同步成功",
                )
            except Exception as exc:
                err_detail = rag_advisor.format_api_error_detail(exc)
                print(f"[Admin Sync Error] {err_detail}", file=sys.stderr, flush=True)
                sync_status.update(
                    label="資料庫建置或 TDX 同步過程發生錯誤",
                    state="error",
                    expanded=True,
                )
                st.error(
                    f"資料同步失敗：{err_detail}",
                    title="TDX 資料與向量同步異常",
                )
else:
    st.session_state["pending_admin_sync"] = False

active_query = str(st.session_state.get("active_query", "")).strip()

if not admin_sync_executed:
    with results_slot.container():
        if st.session_state["validation_warning"]:
            st.warning(st.session_state["validation_warning"], title="輸入提醒")

        if not db_readiness.reachable:
            st.warning(
                f"目前無法連線至目標資料庫（{db_readiness.error_detail}）。請確認資料庫連線設定，或展開左側邊欄底部「資料同步管理（Admin）」檢查同步。",
                title="資料庫連線尚未就緒",
            )
        elif not db_readiness.is_ready:
            st.info(
                "資料庫尚未初始化或尚無已完成向量化的景點資料，請從左側邊欄底部展開「資料同步管理（Admin）」輸入管理員密碼執行一鍵建置與同步。",
                title="資料庫尚未初始化",
            )
        elif active_query:
            city_param = None if selected_city == ALL_CITIES_OPTION else selected_city
            with st.spinner("正在執行 pgvector 語意檢索..."):
                search_start = time.perf_counter()
                results = search_attractions(
                    query=active_query,
                    top_k=int(top_k),
                    city=city_param,
                    engine=engine,
                    model=model,
                )
                elapsed_ms = (time.perf_counter() - search_start) * 1000.0

            metric_col1, metric_col2, metric_col3 = st.columns(3)
            with metric_col1.container(border=True, key="hud_kpi_1"):
                st.metric("命中景點筆數", f"{len(results)} 筆")
            with metric_col2.container(border=True, key="hud_kpi_2"):
                st.metric("檢索耗時", f"{elapsed_ms:.2f} ms")
            with metric_col3.container(border=True, key="hud_kpi_3"):
                st.metric("篩選範圍", selected_city)

            log_status = "empty" if not results else "success"
            logged_answer: str | None = None
            logged_model: str | None = None
            logged_gen_ms = 0.0
            logged_error: str | None = None

            if not results:
                st.info("目前篩選條件下查無相符景點，請嘗試放寬縣市篩選或更換查詢描述。", title="查無結果")
            else:
                if enable_rag:
                    st.subheader("AI 旅遊顧問建議")
                    with st.spinner("AI 旅遊顧問正在依據真實景點資料撰寫建議..."):
                        err_start = time.perf_counter()
                        try:
                            miss_tracker: dict[str, bool] = {}
                            rag_answer, gen_ms, used_model = fetch_cached_rag_advice(
                                query=active_query,
                                city_key=selected_city,
                                top_k=int(top_k),
                                _attractions=results,
                                _miss_tracker=miss_tracker,
                            )
                            if not miss_tracker:
                                rag_advisor.safe_console_print(
                                    f"[RAG Cache Hit] 使用快取結果（未重新呼叫 Gemini API）｜"
                                    f"query={active_query}｜city={selected_city}｜top_k={int(top_k)}｜"
                                    f"model={used_model}｜原始生成耗時={gen_ms:.2f} ms"
                                )
                            logged_answer = rag_answer
                            logged_gen_ms = gen_ms
                            logged_model = used_model
                            with st.container(border=True, key="hud_rag_panel"):
                                st.caption(
                                    f"生成模型：{used_model}｜語意檢索耗時：{elapsed_ms:.2f} ms｜"
                                    f"顧問生成耗時：{gen_ms:.2f} ms"
                                )
                                st.markdown(rag_answer)
                                itinerary_md = build_itinerary_markdown(
                                    query=active_query,
                                    city_label=selected_city,
                                    top_k=int(top_k),
                                    answer=rag_answer,
                                    attractions=results,
                                    model_name=used_model,
                                )
                                with st.container(horizontal=True, horizontal_alignment="right"):
                                    st.download_button(
                                        "下載行程建議 (.md)",
                                        data=itinerary_md,
                                        file_name=f"AI旅遊行程_{datetime.now(TAIPEI_TZ).strftime('%Y%m%d_%H%M')}.md",
                                        mime="text/markdown",
                                        key="download_itinerary_btn",
                                        icon=":material/download:",
                                        on_click="ignore",
                                    )
                        except Exception as exc:
                            logged_gen_ms = round((time.perf_counter() - err_start) * 1000.0, 2)
                            logged_model = rag_advisor.get_gemini_config().model_name
                            err_detail = rag_advisor.format_api_error_detail(exc)
                            logged_error = err_detail
                            log_status = "error"
                            print(f"[Streamlit RAG Error] {err_detail}", file=sys.stderr, flush=True)
                            st.error(
                                f"Gemini API 請求失敗：{err_detail}",
                                title="AI 旅遊顧問建議生成失敗",
                            )

            current_sig = query_logger.build_query_signature(
                query_text=active_query,
                city_filter=selected_city,
                top_k=int(top_k),
                use_rag=bool(enable_rag),
            )
            if st.session_state.get("last_logged_signature") != current_sig:
                query_logger.log_query_event(
                    query_text=active_query,
                    city_filter=city_param,
                    top_k=int(top_k),
                    use_rag=bool(enable_rag),
                    attractions=results,
                    llm_model=logged_model,
                    llm_response=logged_answer,
                    retrieval_ms=elapsed_ms,
                    generation_ms=logged_gen_ms,
                    status=log_status,
                    error_message=logged_error,
                    engine=engine,
                )
                st.session_state["last_logged_signature"] = current_sig

            if results:
                map_points = prepare_map_points(results)
                map_triggered_rank: int | None = None
                clicked_card_rank: int | None = None

                if map_points:
                    map_col, list_col = st.columns([1.05, 1.25], gap="large")
                    with map_col:
                        st.subheader("推薦景點地圖")
                        st.caption(
                            f"已標示 {len(map_points)} / {len(results)} 處具座標景點｜"
                            "#1 亮琥珀金｜#2 起霓虹青（點擊圓點可開啟詳情彈窗）"
                        )
                        deck_chart = build_attractions_deck(map_points)
                        with st.container(border=True, key="hud_map_panel"):
                            map_event = st.pydeck_chart(
                                deck_chart,
                                width="stretch",
                                height=620,
                                on_select="rerun",
                                selection_mode="single-object",
                                key="attractions_pydeck_map",
                                alt=f"顯示 {len(map_points)} 處推薦台灣觀光景點的直向互動地圖並標示排名編號",
                            )
                        map_triggered_rank, next_map_token = resolve_map_selection(
                            selection_event=map_event,
                            map_context=(active_query, selected_city, int(top_k)),
                            handled_token=st.session_state.get("handled_map_selection_token"),
                        )
                        st.session_state["handled_map_selection_token"] = next_map_token
                    list_target = list_col
                else:
                    list_target = st.container()

                with list_target:
                    st.subheader("向量檢索參考來源 (pgvector Top K)")
                    st.caption(
                        f"提供給 AI 旅遊顧問判斷前的 {len(results)} 筆原始語意檢索候選資料（點擊查看詳情或左圖圓點開啟明細）"
                    )
                    with st.container(height=652, border=True, key="hud_list_scroll"):
                        for rank, item in enumerate(results, start=1):
                            sim_float = float(item["similarity"])
                            sim_pct = sim_float * 100.0
                            city_text = format_field_value(item.get("city"))
                            town_raw = str(item.get("town") or "").strip()
                            location_label = f"{city_text} {town_raw}".strip()

                            with st.container(border=True, key=f"hud_card_{rank}"):
                                st.markdown(f"#### #{rank}｜{item['name']}")
                                st.markdown(
                                    f"`{location_label}`　｜　向量相似度：**{sim_pct:.2f}% ({sim_float:.4f})**"
                                )
                                btn_col1, btn_col2 = st.columns(2, gap="small")
                                if btn_col1.button(
                                    "查看詳情",
                                    key=f"detail_btn_{rank}",
                                    icon=":material/visibility:",
                                    width="stretch",
                                ):
                                    clicked_card_rank = rank
                                btn_col2.link_button(
                                    "開啟 Google Maps 導航",
                                    url=build_google_maps_url(item),
                                    key=f"gmap_btn_{rank}",
                                    icon=":material/directions:",
                                    width="stretch",
                                    help=f"於新分頁開啟前往「{item['name']}」的 Google Maps 路線規劃",
                                )

                target_dialog_rank = clicked_card_rank if clicked_card_rank is not None else map_triggered_rank
                if not hud_dialog_opened and target_dialog_rank is not None and 1 <= target_dialog_rank <= len(results):
                    selected_item = results[target_dialog_rank - 1]
                    address_text = format_attraction_address(selected_item, load_cached_address_map())
                    show_attraction_detail_dialog(
                        item=selected_item,
                        rank=target_dialog_rank,
                        address_text=address_text,
                    )
        elif not st.session_state["validation_warning"]:
            st.info(
                "請於上方輸入自然語言旅遊需求並點擊「開始推薦」，或點選左側「範例旅遊需求」快捷按鈕立即體驗。",
                title="準備就緒",
            )
