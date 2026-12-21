import json
import os
import sys
import time
from pathlib import Path
from pprint import pformat
import requests
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

AUTH_URL = "https://tdx.transportdata.tw/auth/realms/TDXConnect/protocol/openid-connect/token"
ATTRACTIONS_URL = "https://tdx.transportdata.tw/api/tourism/service/odata/V2/Tourism/Attraction"
RAW_OUTPUT_PATH = PROJECT_ROOT / "data" / "raw" / "attractions.json"

# Swagger 定義 /service/odata/V2/Tourism/Attraction 的 $top 上限為 500
PAGE_SIZE = 500
REQUEST_DELAY_SECONDS = 1.5
REQUEST_TIMEOUT_SECONDS = 30
MAX_RETRIES = 6


def get_access_token(session: requests.Session) -> str:
    """從 .env 讀取 TDX 金鑰並取得 OAuth2 Access Token。"""
    client_id = (os.getenv("TDX_CLIENT_ID") or "").strip()
    client_secret = (os.getenv("TDX_CLIENT_SECRET") or "").strip()

    missing = []
    if not client_id:
        missing.append("TDX_CLIENT_ID")
    if not client_secret:
        missing.append("TDX_CLIENT_SECRET")
    if missing:
        raise RuntimeError(
            f".env 缺少必要環境變數: {', '.join(missing)}，請先於根目錄 .env 填入有效的 TDX API 金鑰。"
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
    """建立呼叫 TDX OData V2 API 所需的 HTTP Headers。"""
    return {
        "authorization": f"Bearer {access_token}",
        "Accept": "application/json;odata.metadata=none",
        "Accept-Encoding": "gzip",
    }


def fetch_all_attractions(session: requests.Session, access_token: str) -> list[dict]:
    """透過 $top 與 $skip 分頁迴圈下載全台灣完整觀光景點資料。"""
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
                print(f"[Retry] 第 {page} 頁請求異常 ({exc})，{wait_sec}s 後重試 ({attempt}/{MAX_RETRIES})...")
                time.sleep(wait_sec)
                continue

            # 若 Token 過期，重新取得 Token 並重試
            if response.status_code == 401 and attempt < MAX_RETRIES:
                print("[Auth] Access Token 已過期 (HTTP 401)，正在重新取得 Token...")
                access_token = get_access_token(session)
                headers = build_data_headers(access_token)
                continue

            # 若觸發限流 (429) 或暫時性伺服器錯誤 (5xx)，依 Retry-After 或指數退避等待後重試
            if response.status_code in (429, 500, 502, 503, 504) and attempt < MAX_RETRIES:
                retry_after = response.headers.get("Retry-After")
                if retry_after and retry_after.isdigit():
                    wait_sec = max(int(retry_after) + 1, 5)
                else:
                    wait_sec = min(5 * (2 ** (attempt - 1)), 65)
                print(
                    f"[Retry] 第 {page} 頁收到 HTTP {response.status_code}，"
                    f"等待 {wait_sec}s 後重試 ({attempt}/{MAX_RETRIES})...",
                    flush=True,
                )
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

        print(
            f"[Page {page:02d}] HTTP {response.status_code} | "
            f"$skip={skip:<6} | 本頁取得 {batch_count:>3} 筆 | 累計不重複筆數: {len(all_records)}",
            flush=True,
        )

        skip += batch_count
        page += 1
        time.sleep(REQUEST_DELAY_SECONDS)

    if duplicate_count > 0:
        print(f"[Extract] 注意：分頁過程中自動略過了 {duplicate_count} 筆重複 AttractionID。")

    return all_records


def save_raw_json(records: list[dict], output_path: Path) -> float:
    """將完整景點資料以 UTF-8 JSON 格式寫入 data/raw/attractions.json，回傳檔案大小 (MB)。"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)

    size_bytes = output_path.stat().st_size
    size_mb = size_bytes / (1024 * 1024)
    return size_mb


def truncate_text(value: object, max_len: int = 90) -> object:
    if isinstance(value, str) and len(value) > max_len:
        return value[:max_len] + f"... (共 {len(value)} 字)"
    return value


def inspect_output(records: list[dict], output_path: Path, size_mb: float) -> None:
    """印出總筆數、檔案大小與第 1 筆景點的欄位清單及關鍵欄位結構示意。"""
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
        "AlternateNames": first.get("AlternateNames"),
        "Description": truncate_text(first.get("Description")),
        "PostalAddress": first.get("PostalAddress"),
        "LocatedCities": first.get("LocatedCities"),
        "PositionLat": first.get("PositionLat"),
        "PositionLon": first.get("PositionLon"),
        "Geometry": first.get("Geometry"),
        "TrafficInfo": truncate_text(first.get("TrafficInfo")),
        "ParkingInfo": truncate_text(first.get("ParkingInfo")),
        "Tags": first.get("Tags"),
        "AttractionClasses": first.get("AttractionClasses"),
        "ServiceStatus": first.get("ServiceStatus"),
        "ServiceTimeInfo": truncate_text(first.get("ServiceTimeInfo")),
        "FeeInfo": truncate_text(first.get("FeeInfo")),
        "Telephones (前2筆示意)": (first.get("Telephones") or [])[:2],
        "Images (總數與第1筆示意)": {
            "count": len(first.get("Images") or []),
            "first_image": (first.get("Images") or [None])[0],
        },
        "WebsiteUrl": first.get("WebsiteUrl"),
        "UpdateTime": first.get("UpdateTime"),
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
