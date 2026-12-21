from datetime import datetime
import unittest
from urllib.parse import parse_qs, urlparse

from src.itinerary_export import (
    TAIPEI_TZ,
    build_google_maps_url,
    build_itinerary_markdown,
)

SAMPLE_ATTRACTIONS = [
    {
        "id": "A01",
        "name": "內埤海灘",
        "city": "宜蘭縣",
        "town": "蘇澳鎮",
        "latitude": 24.5823,
        "longitude": 121.8731,
        "traffic_info": "搭乘國光客運至南方澳站步行 10 分鐘。",
        "parking_info": "設有免費公共停車場。",
        "fee_info": None,
        "service_time": "",
        "website_url": "https://example.com/neipi",
        "similarity": 0.7388,
    },
    {
        "id": "A02",
        "name": "無座標測試景點",
        "city": "臺南市",
        "town": "中西區",
        "latitude": None,
        "longitude": None,
        "traffic_info": None,
        "parking_info": None,
        "fee_info": "免費",
        "service_time": "全天開放",
        "website_url": None,
        "similarity": 0.6512,
    },
]


class TestItineraryExport(unittest.TestCase):
    def test_google_maps_url_uses_coordinates_or_falls_back_to_name_search(self) -> None:
        coord_url = build_google_maps_url(SAMPLE_ATTRACTIONS[0])
        parsed = urlparse(coord_url)
        query = parse_qs(parsed.query)
        self.assertEqual(parsed.netloc, "www.google.com")
        self.assertEqual(parsed.path, "/maps/dir/")
        self.assertEqual(query["api"], ["1"])
        self.assertEqual(query["destination"], ["24.582300,121.873100"])

        name_url = build_google_maps_url(SAMPLE_ATTRACTIONS[1])
        parsed_name = urlparse(name_url)
        name_query = parse_qs(parsed_name.query)
        self.assertEqual(parsed_name.path, "/maps/search/")
        self.assertEqual(name_query["query"], ["無座標測試景點 臺南市 中西區"])

        nan_url = build_google_maps_url({"name": "NaN 景點", "latitude": float("nan"), "longitude": 121.0})
        self.assertIn("/maps/search/", nan_url)

    def test_itinerary_markdown_contains_meta_advice_attractions_and_nav_links(self) -> None:
        fixed_time = datetime(2026, 12, 19, 10, 30, tzinfo=TAIPEI_TZ)
        markdown_text = build_itinerary_markdown(
            query="想找海景放鬆的地方",
            city_label="不限縣市",
            top_k=2,
            answer="### 推薦景點與推薦原因\n推薦內埤海灘。",
            attractions=SAMPLE_ATTRACTIONS,
            model_name="gemini-3.5-flash",
            generated_at=fixed_time,
        )

        self.assertTrue(markdown_text.startswith("# AI 旅遊顧問行程建議"))
        self.assertIn("想找海景放鬆的地方", markdown_text)
        self.assertIn("不限縣市", markdown_text)
        self.assertIn("gemini-3.5-flash", markdown_text)
        self.assertIn("2026-12-19 10:30", markdown_text)
        self.assertIn("推薦內埤海灘。", markdown_text)
        self.assertIn("### #1 內埤海灘（宜蘭縣 蘇澳鎮）", markdown_text)
        self.assertIn("### #2 無座標測試景點（臺南市 中西區）", markdown_text)
        self.assertIn("73.88%", markdown_text)
        self.assertIn("門票收費：未提供", markdown_text)
        self.assertIn("開放時間：全天開放", markdown_text)
        self.assertIn(build_google_maps_url(SAMPLE_ATTRACTIONS[0]), markdown_text)
        self.assertIn(build_google_maps_url(SAMPLE_ATTRACTIONS[1]), markdown_text)
        self.assertIn("TDX", markdown_text)


if __name__ == "__main__":
    unittest.main()
