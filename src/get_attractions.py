from collections.abc import Callable
import json
from pathlib import Path
from pprint import pformat
import sys
import time
from dotenv import load_dotenv
import requests

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
load_dotenv(PROJECT_ROOT / ".env")

from src.db import get_config_value

AUTH_URL = "https://tdx.transportdata.tw/auth/realms/TDXConnect/protocol/openid-connect/token"
ATTRACTIONS_URL = "https://tdx.transportdata.tw/api/tourism/service/odata/V2/Tourism/Attraction"
RAW_OUTPUT_PATH = PROJECT_ROOT / "data" / "raw" / "attractions.json"

PAGE_SIZE = 500
REQUEST_DELAY_SECONDS = 1.5
REQUEST_TIMEOUT_SECONDS = 30
MAX_RETRIES = 6


def get_access_token(session: requests.Session) -> str:
    client_id = get_config_value("TDX_CLIENT_ID", "")
    client_secret = get_config_value("TDX_CLIENT_SECRET", "")

    missing = []
    if not client_id:
        missing.append("TDX_CLIENT_ID")
    if not client_secret:
        missing.append("TDX_CLIENT_SECRET")
    if missing:
        raise RuntimeError(
            f"缺少必要設定: {', '.join(missing)}，請於 .env 或雲端 Secrets 填入有效的 TDX API 金鑰。"
        )

    payload = {
        "grant_type": "client_credentials",
        "client_id": client_id,
        "client_secret": client_secret,
    }
    headers = {"content-type": "application/x-www-form-urlencoded"}

    print(f"[Auth] 正在向 TDX 請求 Access Token ({AUTH_URL}) ...")
    try:
        response = session.post(
            AUTH_URL,
            data=payload,
            headers=headers,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
    except requests.RequestException as exc:
        raise RuntimeError(f"[Auth] TDX Token 請求發生網路例外: {exc}") from exc

    if response.status_code != 200:
        raise RuntimeError(
            f"[Auth] 取得 Access Token 失敗！HTTP 狀態碼: {response.status_code}，回應內容: {response.text}"
        )

    try:
        token_data = response.json()
    except ValueError as exc:
        raise RuntimeError(f"[Auth] Token 回應非合法 JSON: {response.text}") from exc

    access_token = token_data.get("access_token")
    if not access_token:
        raise RuntimeError(f"[Auth] 回應中未包含 access_token: {response.text}")

    expires_in = token_data.get("expires_in", "unknown")
    print(f"[Auth] 成功取得 Access Token！(HTTP 200, expires_in={expires_in}s)")
    return access_token


def build_data_headers(access_token: str) -> dict[str, str]:
    return {
        "authorization": f"Bearer {access_token}",
        "Accept": "application/json;odata.metadata=none",
        "Accept-Encoding": "gzip",
    }


def fetch_all_attractions(
    session: requests.Session,
    access_token: str,
    progress_callback: Callable[[str], None] | None = None,
) -> list[dict]:
    headers = build_data_headers(access_token)
    all_records: list[dict] = []
    seen_ids: set[str] = set()
    duplicate_count = 0

    skip = 0
    page = 1

    print(
        f"\n[Extract] 開始分頁下載全台觀光景點資料 "
        f"(單頁筆數 $top={PAGE_SIZE}, 請求間隔={REQUEST_DELAY_SECONDS}s) ..."
    )

    while True:
        params = {
            "$top": PAGE_SIZE,
            "$skip": skip,
        }

        response = None
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                response = session.get(
                    ATTRACTIONS_URL,
                    headers=headers,
                    params=params,
                    timeout=REQUEST_TIMEOUT_SECONDS,
                )
            except requests.RequestException as exc:
                if attempt == MAX_RETRIES:
                    raise RuntimeError(
                        f"[Extract] 第 {page} 頁 ($skip={skip}) 網路請求失敗 (重試 {MAX_RETRIES} 次): {exc}"
                    ) from exc
                wait_sec = attempt * 2
                retry_msg = f"TDX 第 {page} 頁網路異常，等待 {wait_sec} 秒後重試 ({attempt}/{MAX_RETRIES})..."
                print(f"[Retry] {retry_msg}", flush=True)
                if progress_callback:
                    progress_callback(retry_msg)
                time.sleep(wait_sec)
                continue

            if response.status_code == 401 and attempt < MAX_RETRIES:
                print("[Auth] Access Token 已過期 (HTTP 401)，正在重新取得 Token...")
                access_token = get_access_token(session)
                headers = build_data_headers(access_token)
                continue

            if response.status_code in (429, 500, 502, 503, 504) and attempt < MAX_RETRIES:
                retry_after = response.headers.get("Retry-After")
                if retry_after and retry_after.isdigit():
                    wait_sec = max(int(retry_after) + 1, 5)
                else:
                    wait_sec = min(5 * (2 ** (attempt - 1)), 65)
                rate_msg = (
                    f"TDX 第 {page} 頁觸發限流保護 (HTTP {response.status_code})，"
                    f"依規範等待 {wait_sec} 秒後自動續傳 ({attempt}/{MAX_RETRIES})..."
                )
                print(f"[Retry] {rate_msg}", flush=True)
                if progress_callback:
                    progress_callback(rate_msg)
                time.sleep(wait_sec)
                continue

            break

        assert response is not None
        if response.status_code != 200:
            raise RuntimeError(
                f"[Extract] 第 {page} 頁 ($skip={skip}) 請求失敗！"
                f"HTTP 狀態碼: {response.status_code}，回應內容: {response.text[:500]}"
            )

        try:
            payload = response.json()
        except ValueError as exc:
            raise RuntimeError(
                f"[Extract] 第 {page} 頁 ($skip={skip}) 回應非合法 JSON: {response.text[:500]}"
            ) from exc

        if isinstance(payload, dict) and "value" in payload:
            batch = payload["value"]
        elif isinstance(payload, list):
            batch = payload
        else:
            raise RuntimeError(f"[Extract] 未預期的資料格式: {type(payload).__name__}")

        batch_count = len(batch)
        if batch_count == 0:
            print(f"[Page {page:02d}] HTTP 200 | $skip={skip:<6} | 本頁取得   0 筆 -> 已無更多資料，結束分頁。")
            break

        for item in batch:
            attr_id = item.get("AttractionID")
            if attr_id and attr_id in seen_ids:
                duplicate_count += 1
                continue
            if attr_id:
                seen_ids.add(attr_id)
            all_records.append(item)

        page_msg = f"TDX 分頁下載第 {page:02d} 頁完成：本頁 {batch_count} 筆，累計不重複 {len(all_records):,} 筆"
        print(
            f"[Page {page:02d}] HTTP {response.status_code} | "
            f"$skip={skip:<6} | 本頁取得 {batch_count:>3} 筆 | 累計不重複筆數: {len(all_records)}",
            flush=True,
        )
        if progress_callback:
            progress_callback(page_msg)

        skip += batch_count
        page += 1
        time.sleep(REQUEST_DELAY_SECONDS)

    if duplicate_count > 0:
        print(f"[Extract] 注意：分頁過程中自動略過了 {duplicate_count} 筆重複 AttractionID。")

    return all_records


def save_raw_json(records: list[dict], output_path: Path) -> float:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)

    size_bytes = output_path.stat().st_size
    return size_bytes / (1024 * 1024)


def truncate_text(value: object, max_len: int = 90) -> object:
    if isinstance(value, str) and len(value) > max_len:
        return value[:max_len] + f"... (共 {len(value)} 字)"
    return value


def inspect_output(records: list[dict], output_path: Path, size_mb: float) -> None:
    print("\n" + "=" * 70)
    print("=== 下載結果與輸出檔案驗證 ===")
    print("=" * 70)
    print(f"儲存路徑   : {output_path}")
    print(f"下載總筆數 : {len(records)} 筆")
    print(f"檔案大小   : {size_mb:.2f} MB ({output_path.stat().st_size:,} bytes)")

    if not records:
        print("警告：下載結果為空陣列，無欄位可檢視。")
        return

    first = records[0]
    keys = list(first.keys())
    print(f"\n--- 第 1 筆資料所有欄位名稱 (共 {len(keys)} 個 keys) ---")
    print(keys)

    sample_preview = {
        "AttractionID": first.get("AttractionID"),
        "AttractionName": first.get("AttractionName"),
        "Description": truncate_text(first.get("Description")),
        "PostalAddress": first.get("PostalAddress"),
        "LocatedCities": first.get("LocatedCities"),
        "PositionLat": first.get("PositionLat"),
        "PositionLon": first.get("PositionLon"),
        "TrafficInfo": truncate_text(first.get("TrafficInfo")),
        "ParkingInfo": truncate_text(first.get("ParkingInfo")),
        "Tags": first.get("Tags"),
        "ServiceTimeInfo": truncate_text(first.get("ServiceTimeInfo")),
        "FeeInfo": truncate_text(first.get("FeeInfo")),
        "WebsiteUrl": first.get("WebsiteUrl"),
    }

    print("\n--- 第 1 筆資料關鍵欄位結構與內容示意 ---")
    print(pformat(sample_preview, sort_dicts=False, width=100))


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(errors="replace")

    start_time = time.time()
    try:
        with requests.Session() as session:
            access_token = get_access_token(session)
            records = fetch_all_attractions(session, access_token)

        size_mb = save_raw_json(records, RAW_OUTPUT_PATH)
        inspect_output(records, RAW_OUTPUT_PATH, size_mb)
        elapsed = time.time() - start_time
        print(f"\n[Done] Phase 2 資料下載完成，總耗時 {elapsed:.1f} 秒。")
    except Exception as exc:
        print(f"\n[ERROR] 執行失敗: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
