import unittest
from sqlalchemy import text

from src.db import get_db_config, get_engine
from src.create_bi_views import (
    BI_VIEW_NAME,
    build_bi_view_ddl,
    create_bi_view,
    fetch_bi_view_stats,
    get_powerbi_connection_info,
)


class TestBiViews(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.engine = get_engine()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.engine.dispose()

    def test_db_config_and_powerbi_connection_info(self) -> None:
        cfg = get_db_config()
        info = get_powerbi_connection_info()
        self.assertEqual(info["host"], cfg.host)
        self.assertEqual(info["port"], cfg.port)
        self.assertEqual(info["database"], cfg.database)
        self.assertEqual(info["view_name"], BI_VIEW_NAME)
        self.assertNotIn("password", info)

    def test_two_tier_classification_and_integer_flags_on_temp_fixture(self) -> None:
        _, create_view_sql = build_bi_view_ddl(
            source_table="pg_temp.temp_attractions_bi_test",
            view_name="pg_temp.temp_vw_attractions_bi_test",
        )
        with self.engine.begin() as conn:
            conn.execute(
                text(
                    """
                    CREATE TEMP TABLE temp_attractions_bi_test (
                        id TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        city TEXT,
                        town TEXT,
                        description TEXT,
                        latitude DOUBLE PRECISION,
                        longitude DOUBLE PRECISION,
                        tags TEXT,
                        website_url TEXT
                    ) ON COMMIT DROP;
                    """
                )
            )
            conn.execute(
                text(
                    """
                    INSERT INTO pg_temp.temp_attractions_bi_test
                        (id, name, city, town, description, latitude, longitude, tags, website_url)
                    VALUES
                        ('t1', '象山夜景觀景台', '臺北市', '信義區', '鄰近森林步道與百年古廟，可俯瞰城市夜景', 25.027, 121.576, '', 'https://example.com/1'),
                        ('t2', '礁溪碳酸溫泉會館', '宜蘭縣', '礁溪鄉', '提供泡湯服務，附近有親子公園', NULL, 121.771, '溫泉, 泡湯', NULL),
                        ('t3', '無分類測試商場', '臺中市', '西屯區', '一般百貨購物空間', 24.164, 120.640, '', NULL);
                    """
                )
            )
            conn.execute(text(create_view_sql))
            rows = conn.execute(
                text(
                    """
                    SELECT
                        id,
                        has_coordinates,
                        theme_category,
                        is_seaview,
                        is_forest_trail,
                        is_historic,
                        is_hotspring,
                        is_family,
                        is_nightview
                    FROM pg_temp.temp_vw_attractions_bi_test
                    ORDER BY id;
                    """
                )
            ).mappings().all()

        self.assertEqual(len(rows), 3)

        r1 = rows[0]
        self.assertEqual(r1["has_coordinates"], 1)
        self.assertEqual(r1["theme_category"], "夜景/觀景")
        self.assertEqual(r1["is_nightview"], 1)
        self.assertEqual(r1["is_forest_trail"], 1)
        self.assertEqual(r1["is_historic"], 1)
        self.assertIsInstance(r1["has_coordinates"], int)

        r2 = rows[1]
        self.assertEqual(r2["has_coordinates"], 0)
        self.assertEqual(r2["theme_category"], "溫泉/泡湯")
        self.assertEqual(r2["is_hotspring"], 1)
        self.assertEqual(r2["is_family"], 1)

        r3 = rows[2]
        self.assertEqual(r3["has_coordinates"], 1)
        self.assertEqual(r3["theme_category"], "其他")
        self.assertEqual(r3["is_seaview"], 0)

    def test_production_bi_view_creation_idempotency_and_counts(self) -> None:
        create_bi_view(self.engine)
        create_bi_view(self.engine)

        total_count, category_rows = fetch_bi_view_stats(self.engine)
        self.assertEqual(total_count, 5946)
        self.assertEqual(sum(cnt for _, cnt in category_rows), 5946)

        expected_categories = {
            "海景/海岸",
            "森林/步道",
            "溫泉/泡湯",
            "古蹟/歷史",
            "親子/公園",
            "夜景/觀景",
            "其他",
        }
        actual_categories = {cat for cat, _ in category_rows}
        self.assertEqual(actual_categories, expected_categories)

        with self.engine.connect() as conn:
            col_types = dict(
                conn.execute(
                    text(
                        """
                        SELECT column_name, data_type
                        FROM information_schema.columns
                        WHERE table_schema = 'public' AND table_name = :view_name;
                        """
                    ),
                    {"view_name": BI_VIEW_NAME},
                ).fetchall()
            )

        expected_int_cols = [
            "has_coordinates",
            "is_seaview",
            "is_forest_trail",
            "is_historic",
            "is_hotspring",
            "is_family",
            "is_nightview",
        ]
        for col in expected_int_cols:
            self.assertEqual(col_types.get(col), "integer")


if __name__ == "__main__":
    unittest.main()
