import unittest

from src.db import dispose_shared_engine
from src.semantic_search import (
    RESULT_FIELDS,
    get_cached_embedding_model,
    normalize_city,
    search_attractions,
)


class TestSemanticSearch(unittest.TestCase):
    @classmethod
    def tearDownClass(cls) -> None:
        dispose_shared_engine()

    def test_normalize_city_tai_variant_abbreviations_and_ambiguous_guards(self) -> None:
        self.assertIsNone(normalize_city(None))
        self.assertIsNone(normalize_city(""))
        self.assertIsNone(normalize_city("   "))
        self.assertEqual(normalize_city("台北市"), "臺北市")
        self.assertEqual(normalize_city("台中市"), "臺中市")
        self.assertEqual(normalize_city("台南市"), "臺南市")
        self.assertEqual(normalize_city("台東縣"), "臺東縣")
        self.assertEqual(normalize_city("  台北  "), "臺北市")
        self.assertEqual(normalize_city("新北"), "新北市")
        self.assertEqual(normalize_city("花蓮"), "花蓮縣")
        self.assertEqual(normalize_city("宜蘭"), "宜蘭縣")
        self.assertEqual(normalize_city("新竹"), "新竹")
        self.assertEqual(normalize_city("嘉義"), "嘉義")
        self.assertEqual(normalize_city("新竹市"), "新竹市")
        self.assertEqual(normalize_city("嘉義縣"), "嘉義縣")

    def test_invalid_query_and_top_k_raise_value_error(self) -> None:
        with self.assertRaises(ValueError):
            search_attractions("")
        with self.assertRaises(ValueError):
            search_attractions("   \n\t  ")
        with self.assertRaises(ValueError):
            search_attractions("海景", top_k=0)
        with self.assertRaises(ValueError):
            search_attractions("海景", top_k=-2)

    def test_embedding_model_singleton_cache(self) -> None:
        first_model = get_cached_embedding_model()
        second_model = get_cached_embedding_model()
        self.assertIs(first_model, second_model)

    def test_unfiltered_search_fields_similarity_range_and_descending_order(self) -> None:
        results = search_attractions("想找海景放鬆的地方", top_k=5)
        self.assertEqual(len(results), 5)

        expected_keys = {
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
            "similarity",
        }
        self.assertEqual(set(RESULT_FIELDS), expected_keys)

        similarities: list[float] = []
        for item in results:
            self.assertEqual(set(item.keys()), expected_keys)
            sim = item["similarity"]
            self.assertIsInstance(sim, float)
            self.assertGreaterEqual(sim, -1.0)
            self.assertLessEqual(sim, 1.0)
            self.assertEqual(sim, round(sim, 4))
            similarities.append(sim)

        for idx in range(len(similarities) - 1):
            self.assertGreaterEqual(similarities[idx], similarities[idx + 1])

    def test_city_filtered_search_and_hnsw_iterative_scan_completeness(self) -> None:
        taipei_results = search_attractions("博物館與歷史古蹟", top_k=5, city="台北市")
        self.assertEqual(len(taipei_results), 5)
        for item in taipei_results:
            self.assertEqual(item["city"], "臺北市")

        yilan_results = search_attractions("看海吹海風放鬆", top_k=5, city="宜蘭")
        self.assertEqual(len(yilan_results), 5)
        for item in yilan_results:
            self.assertEqual(item["city"], "宜蘭縣")


if __name__ == "__main__":
    unittest.main()
