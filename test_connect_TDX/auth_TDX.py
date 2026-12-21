import os
from pathlib import Path
from pprint import pprint
import sys
from dotenv import load_dotenv
import requests

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

app_id = (os.getenv("TDX_CLIENT_ID") or "").strip()
app_key = (os.getenv("TDX_CLIENT_SECRET") or "").strip()

auth_url = "https://tdx.transportdata.tw/auth/realms/TDXConnect/protocol/openid-connect/token"
url = "https://tdx.transportdata.tw/api/tourism/service/odata/V2/Tourism/Attraction"
params = {
    "$top": 3,
}


class Auth:

    def __init__(self, app_id: str, app_key: str) -> None:
        self.app_id = app_id
        self.app_key = app_key

    def get_auth_data(self) -> dict[str, str]:
        return {
            "grant_type": "client_credentials",
            "client_id": self.app_id,
            "client_secret": self.app_key,
        }

    def get_access_token(self) -> tuple[str, requests.Response]:
        response = requests.post(
            auth_url,
            data=self.get_auth_data(),
            headers={"content-type": "application/x-www-form-urlencoded"},
            timeout=15,
        )
        response.raise_for_status()
        auth_json = response.json()
        access_token = auth_json.get("access_token")
        if not access_token:
            raise RuntimeError(f"無法取得 access_token，回傳內容: {response.text}")
        return access_token, response


class DataClient:

    def __init__(self, access_token: str) -> None:
        self.access_token = access_token

    def get_data_header(self) -> dict[str, str]:
        return {
            "authorization": f"Bearer {self.access_token}",
            "Accept": "application/json;odata.metadata=none",
            "Accept-Encoding": "gzip",
        }


if __name__ == "__main__":
    if not app_id or not app_key:
        print(
            "[ERROR] 請先於專案根目錄 .env 設定 TDX_CLIENT_ID 與 TDX_CLIENT_SECRET。",
            file=sys.stderr,
        )
        sys.exit(1)

    auth_client = Auth(app_id, app_key)
    access_token, auth_response = auth_client.get_access_token()

    client = DataClient(access_token)
    data_response = requests.get(
        url,
        headers=client.get_data_header(),
        params=params,
        timeout=15,
    )

    if data_response.status_code == 401:
        access_token, auth_response = auth_client.get_access_token()
        client = DataClient(access_token)
        data_response = requests.get(
            url,
            headers=client.get_data_header(),
            params=params,
            timeout=15,
        )

    data_response.raise_for_status()

    print("Auth status:", auth_response.status_code)
    print("Data status:", data_response.status_code)
    pprint(data_response.json())
