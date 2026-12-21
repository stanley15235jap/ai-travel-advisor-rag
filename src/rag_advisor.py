from datetime import datetime
from pathlib import Path
import sys
import time
from typing import Any, TextIO
from google import genai
from google.genai import types

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.db import (
    GeminiConfig,
    dispose_shared_engine,
    get_gemini_config,
)
from src.semantic_search import search_attractions

DEFAULT_TEMPERATURE = 0.2
MISSING_DATA_LABEL = "資料未提供"
LOG_DIVIDER = "=" * 88
LOG_SUBDIVIDER = "-" * 88

SYSTEM_INSTRUCTION = """你是一位專業、務實的台灣在地 AI 旅遊顧問。請嚴格遵守以下規範回答使用者的旅遊需求：
1. 嚴格依據下方提供的「檢索到的真實景點資料」作答，不可捏造資料中不存在的景點名稱、門票金額、公車路線或開放時間。
2. 若某項欄位內容標示為「資料未提供」或缺乏特定細節（例如未提供門票收費或大眾運輸班次），必須誠實告知「資料未提供」，並給予合理的查詢管道或規劃建議方向，禁止自行猜測數字或班次。
3. 全文請使用台灣繁體中文，條理分明地依序輸出以下四大段落標題：
### 推薦景點與推薦原因
### 交通建議
### 門票／預算與注意事項
### 一日或半日遊順遊建議"""


def format_context_field(value: Any) -> str:
    if value is None:
        return MISSING_DATA_LABEL
    cleaned = str(value).strip()
    return cleaned if cleaned else MISSING_DATA_LABEL


def format_api_error_detail(exc: BaseException) -> str:
    message = str(exc).strip() or repr(exc)
    return f"[{type(exc).__name__}] {message}"


def mask_api_key(api_key: str) -> str:
    cleaned = str(api_key or "").strip()
    if not cleaned:
        return "(未設定)"
    if len(cleaned) <= 8:
        return "*" * len(cleaned)
    return f"{cleaned[:4]}{'*' * 8}{cleaned[-4:]}（長度 {len(cleaned)}）"


def safe_console_print(message: str, stream: TextIO | None = None) -> None:
    target = stream if stream is not None else sys.stdout
    try:
        print(message, file=target, flush=True)
    except UnicodeEncodeError:
        encoding = getattr(target, "encoding", None) or "utf-8"
        fallback = str(message).encode(encoding, errors="replace").decode(encoding, errors="replace")
        try:
            print(fallback, file=target, flush=True)
        except Exception:
            pass
    except Exception:
        pass


def build_rag_prompt(query: str, attractions: list[dict[str, Any]]) -> str:
    if query is None or not str(query).strip():
        raise ValueError("查詢文字 query 不可為空字串。")

    clean_query = str(query).strip()
    blocks: list[str] = []

    for idx, item in enumerate(attractions, start=1):
        city = format_context_field(item.get("city"))
        town_raw = str(item.get("town") or "").strip()
        location = f"{city} {town_raw}".strip() if city != MISSING_DATA_LABEL else MISSING_DATA_LABEL
        sim = item.get("similarity")
        sim_str = f"{float(sim):.4f}" if sim is not None else MISSING_DATA_LABEL

        block = "\n".join(
            [
                f"【景點 #{idx}】",
                f"- 景點名稱：{format_context_field(item.get('name'))}",
                f"- 縣市鄉鎮：{location}",
                f"- 語意相似度：{sim_str}",
                f"- 主題標籤：{format_context_field(item.get('tags'))}",
                f"- 景點介紹：{format_context_field(item.get('description'))}",
                f"- 交通資訊：{format_context_field(item.get('traffic_info'))}",
                f"- 停車資訊：{format_context_field(item.get('parking_info'))}",
                f"- 門票收費：{format_context_field(item.get('fee_info'))}",
                f"- 開放時間：{format_context_field(item.get('service_time'))}",
                f"- 官方網站：{format_context_field(item.get('website_url'))}",
            ]
        )
        blocks.append(block)

    context_section = "\n\n".join(blocks) if blocks else "（查無檢索景點資料）"
    return (
        f"以下為系統從交通部觀光署 TDX 資料庫檢索出的真實景點資料：\n\n"
        f"{context_section}\n\n"
        f"請嚴格根據上述真實景點資料（切勿捏造未提供的票價或路線，缺漏處請註明「{MISSING_DATA_LABEL}」），"
        f"針對以下使用者旅遊需求提供完整的繁體中文旅遊顧問建議：\n"
        f"使用者旅遊需求：{clean_query}"
    )


def call_gemini_generate(
    prompt: str,
    gemini_cfg: GeminiConfig | None = None,
) -> tuple[str, str]:
    cfg = gemini_cfg if gemini_cfg is not None else get_gemini_config()
    try:
        if not cfg.api_key:
            raise ValueError("未設定 GEMINI_API_KEY 環境變數，請於根目錄 .env 填入有效金鑰。")

        safe_console_print(
            "\n".join(
                [
                    "",
                    LOG_DIVIDER,
                    f"[Gemini API Request] {datetime.now().astimezone().isoformat(timespec='seconds')}",
                    LOG_DIVIDER,
                    f"model              : {cfg.model_name}",
                    f"api_key            : {mask_api_key(cfg.api_key)}",
                    f"temperature        : {DEFAULT_TEMPERATURE}",
                    f"prompt_chars       : {len(prompt)}",
                    LOG_SUBDIVIDER,
                    "[system_instruction]",
                    SYSTEM_INSTRUCTION,
                    LOG_SUBDIVIDER,
                    "[contents / prompt]",
                    prompt,
                    LOG_DIVIDER,
                ]
            )
        )

        client = genai.Client(api_key=cfg.api_key)
        api_start = time.perf_counter()
        response = client.models.generate_content(
            model=cfg.model_name,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                temperature=DEFAULT_TEMPERATURE,
            ),
        )
        api_elapsed_ms = (time.perf_counter() - api_start) * 1000.0
        answer_text = (response.text or "").strip()
        usage = getattr(response, "usage_metadata", None)
        usage_lines = (
            [
                f"prompt_token_count     : {getattr(usage, 'prompt_token_count', None)}",
                f"candidates_token_count : {getattr(usage, 'candidates_token_count', None)}",
                f"total_token_count      : {getattr(usage, 'total_token_count', None)}",
            ]
            if usage is not None
            else ["usage_metadata         : (API 未回傳 Token 用量資訊)"]
        )

        safe_console_print(
            "\n".join(
                [
                    LOG_DIVIDER,
                    f"[Gemini API Response] {datetime.now().astimezone().isoformat(timespec='seconds')}",
                    LOG_DIVIDER,
                    f"model                  : {cfg.model_name}",
                    f"elapsed_ms             : {api_elapsed_ms:.2f}",
                    *usage_lines,
                    f"response_chars         : {len(answer_text)}",
                    LOG_SUBDIVIDER,
                    "[response.text]",
                    answer_text or "(空字串)",
                    LOG_DIVIDER,
                    "",
                ]
            )
        )

        if not answer_text:
            raise RuntimeError(f"Gemini API ({cfg.model_name}) 回傳內容為空字串。")
        return answer_text, cfg.model_name
    except Exception as exc:
        detail = format_api_error_detail(exc)
        safe_console_print(f"[Gemini API Error] {detail}", stream=sys.stderr)
        raise


def generate_travel_advice(
    query: str,
    top_k: int = 5,
    city: str | None = None,
) -> dict[str, Any]:
    cfg = get_gemini_config()

    retrieve_start = time.perf_counter()
    attractions = search_attractions(query=query, top_k=top_k, city=city)
    retrieval_ms = (time.perf_counter() - retrieve_start) * 1000.0

    if not attractions:
        return {
            "answer": (
                "目前在指定的篩選條件下查無相符的真實景點資料。"
                "為避免產生未經證實的建議，請嘗試放寬縣市篩選或更換旅遊需求關鍵描述。"
            ),
            "attractions": [],
            "retrieval_ms": round(retrieval_ms, 2),
            "generation_ms": 0.0,
            "model": cfg.model_name,
        }

    prompt = build_rag_prompt(query=query, attractions=attractions)
    gen_start = time.perf_counter()
    answer, used_model = call_gemini_generate(prompt=prompt, gemini_cfg=cfg)
    generation_ms = (time.perf_counter() - gen_start) * 1000.0

    return {
        "answer": answer,
        "attractions": attractions,
        "retrieval_ms": round(retrieval_ms, 2),
        "generation_ms": round(generation_ms, 2),
        "model": used_model,
    }


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(errors="replace")

    test_query = "想找海景放鬆的地方，不開車怎麼去？"
    print("=" * 76)
    print("=== Phase 9: RAG + Gemini LLM Travel Advisor End-to-End Test ===")
    print("=" * 76)
    print(f"[Query] {test_query}")

    try:
        result = generate_travel_advice(query=test_query, top_k=5, city=None)
        print(f"[Model] {result['model']}")
        print(f"[Timing] 語意檢索耗時 (retrieval_ms) : {result['retrieval_ms']:.2f} ms")
        print(f"[Timing] LLM 生成耗時 (generation_ms): {result['generation_ms']:.2f} ms")
        print(f"[Hits]   檢索命中景點數量            : {len(result['attractions'])} 筆")
        for idx, attr in enumerate(result["attractions"], start=1):
            loc = f"{attr.get('city', '')} {attr.get('town', '')}".strip()
            print(f"  #{idx} {attr['name']} ({loc}) | similarity={attr['similarity']:.4f}")

        print("\n" + "=" * 76)
        print("=== Gemini AI 旅遊顧問完整建議回覆 ===")
        print("=" * 76)
        print(result["answer"])
        print("\n[Done] Phase 9 RAG 端到端測試執行成功！")
    except Exception as exc:
        detail = format_api_error_detail(exc)
        print(f"\n[FATAL] Phase 9 端到端執行失敗：{detail}", file=sys.stderr, flush=True)
        sys.exit(1)
    finally:
        dispose_shared_engine()


if __name__ == "__main__":
    main()
