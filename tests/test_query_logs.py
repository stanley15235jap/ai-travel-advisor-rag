import io
import unittest
from unittest.mock import MagicMock, patch
from sqlalchemy import text

from src.db import get_db_config, get_engine
from src.query_logger import (
    QUERY_LOGS_BI_VIEW,
    QUERY_LOGS_TABLE,
    QUERY_THEME_CATEGORIES,
    build_query_logs_table_ddl,
    build_query_logs_view_ddl,
    build_query_signature,
    get_powerbi_v2_connection_info,
    init_query_logs_table,
    log_query_event,
    normalize_city_filter,
)


class TestQueryLogs(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.engine = get_engine()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.engine.dispose()

    def test_powerbi_v2_connection_info_and_city_signature_helpers(self) -> None:
        cfg = get_db_config()
        info = get_powerbi_v2_connection_info()
        self.assertEqual(info["host"], cfg.host)
        self.assertEqual(info["port"], cfg.port)
        self.assertEqual(info["database"], cfg.database)
        self.assertEqual(info["table_name"], QUERY_LOGS_TABLE)
        self.assertEqual(info["view_name"], QUERY_LOGS_BI_VIEW)
        self.assertNotIn("password", info)

        self.assertIsNone(normalize_city_filter(None))
        self.assertIsNone(normalize_city_filter("   "))
        self.assertIsNone(normalize_city_filter("不限縣市"))
        self.assertEqual(normalize_city_filter("台北市"), "臺北市")
        self.assertEqual(normalize_city_filter("新北"), "新北市")

        sig_a = build_query_signature(" 想找海景 ", "台北市", 5, True)
        sig_b = build_query_signature("想找海景", "臺北市", 5, True)
        sig_c = build_query_signature("想找海景", "臺北市", 5, False)
        sig_d = build_query_signature("想找海景", None, 5, True)
        sig_e = build_query_signature("想找海景", "不限縣市", 5, True)
        self.assertEqual(sig_a, sig_b)
        self.assertNotEqual(sig_a, sig_c)
        self.assertEqual(sig_d, sig_e)

    def test_table_and_view_ddl_timezone_8_themes_and_flags_on_temp_fixture(self) -> None:
        create_table_sql, _, _ = build_query_logs_table_ddl(
            table_name="pg_temp.temp_query_logs_test",
        )
        _, create_view_sql = build_query_logs_view_ddl(
            source_table="pg_temp.temp_query_logs_test",
            view_name="pg_temp.temp_vw_query_logs_bi_test",
        )

        with self.engine.connect() as conn:
            trans = conn.begin()
            try:
                conn.execute(text(create_table_sql))
                conn.execute(text(create_view_sql))

                inserted_id = log_query_event(
                    query_text="想找海景放鬆的地方",
                    city_filter="不限縣市",
                    top_k=5,
                    use_rag=True,
                    attractions=[
                        {"id": "A01", "name": "內埤海灘"},
                        {"id": "A02", "name": "外澳服務區"},
                    ],
                    llm_model="gemini-3.5-flash",
                    llm_response="推薦前往內埤海灘與外澳服務區。",
                    retrieval_ms=21.35,
                    generation_ms=1520.45,
                    status="success",
                    error_message=None,
                    connection=conn,
                    table_name="pg_temp.temp_query_logs_test",
                )
                self.assertIsNotNone(inserted_id)

                err_id = log_query_event(
                    query_text="帶長輩散步無障礙平緩路線",
                    city_filter="台北市",
                    top_k=3,
                    use_rag=True,
                    attractions=[{"id": "B01", "name": "大安森林公園"}],
                    llm_model="gemini-3.5-flash",
                    llm_response=None,
                    retrieval_ms=18.2,
                    generation_ms=120.5,
                    status="error",
                    error_message="[ClientError] 429 RESOURCE_EXHAUSTED",
                    connection=conn,
                    table_name="pg_temp.temp_query_logs_test",
                )
                self.assertIsNotNone(err_id)

                empty_id = log_query_event(
                    query_text="適合親子同樂的農場",
                    city_filter="連江縣",
                    top_k=5,
                    use_rag=False,
                    attractions=[],
                    llm_model=None,
                    llm_response=None,
                    retrieval_ms=12.0,
                    generation_ms=0.0,
                    status="empty",
                    error_message=None,
                    connection=conn,
                    table_name="pg_temp.temp_query_logs_test",
                )
                self.assertIsNotNone(empty_id)

                conn.execute(
                    text(
                        """
                        INSERT INTO pg_temp.temp_query_logs_test
                            (created_at, query_text, city_filter, top_k, use_rag, hit_count, retrieval_ms, generation_ms, status)
                        VALUES
                            ('2026-12-17 18:30:00+00', '宜蘭礁溪泡溫泉湯屋', '宜蘭縣', 5, TRUE, 4, 15.0, 900.0, 'success'),
                            ('2026-12-17 06:15:00+00', '看夕陽夜景觀星好去處', NULL, 5, FALSE, 5, 16.0, 0.0, 'success'),
                            ('2026-12-17 07:00:00+00', '阿里山森林步道登山健行', '嘉義縣', 5, FALSE, 5, 19.0, 0.0, 'success'),
                            ('2026-12-17 08:00:00+00', '台南百年古蹟老街博物館', '臺南市', 5, TRUE, 5, 20.0, 1100.0, 'success'),
                            ('2026-12-17 09:00:00+00', '週末隨意逛街喝咖啡', NULL, 5, FALSE, 2, 14.0, 0.0, 'success');
                        """
                    )
                )

                raw_first = conn.execute(
                    text(
                        "SELECT city_filter, matched_attraction_ids, matched_attraction_names "
                        "FROM pg_temp.temp_query_logs_test WHERE id = :id;"
                    ),
                    {"id": inserted_id},
                ).mappings().one()
                self.assertIsNone(raw_first["city_filter"])
                self.assertEqual(raw_first["matched_attraction_ids"], ["A01", "A02"])
                self.assertEqual(raw_first["matched_attraction_names"], ["內埤海灘", "外澳服務區"])

                view_rows = conn.execute(
                    text("SELECT * FROM pg_temp.temp_vw_query_logs_bi_test ORDER BY id;")
                ).mappings().all()
                self.assertEqual(len(view_rows), 8)

                v1 = view_rows[0]
                self.assertEqual(v1["city_filter"], "不限縣市")
                self.assertEqual(v1["matched_attraction_ids_text"], "A01, A02")
                self.assertEqual(v1["matched_attraction_names_text"], "內埤海灘, 外澳服務區")
                self.assertEqual(v1["query_theme"], "海景/海岸")
                self.assertEqual(v1["use_rag_flag"], 1)
                self.assertEqual(v1["has_hit_flag"], 1)
                self.assertEqual(v1["is_error_flag"], 0)
                self.assertAlmostEqual(v1["total_latency_ms"], 1541.80, places=2)

                v2 = view_rows[1]
                self.assertEqual(v2["city_filter"], "臺北市")
                self.assertEqual(v2["query_theme"], "長輩/無障礙")
                self.assertEqual(v2["is_error_flag"], 1)
                self.assertIn("429 RESOURCE_EXHAUSTED", v2["error_message"])

                v3 = view_rows[2]
                self.assertEqual(v3["use_rag_flag"], 0)
                self.assertEqual(v3["has_hit_flag"], 0)
                self.assertEqual(v3["matched_attraction_names_text"], "")
                self.assertEqual(v3["query_theme"], "親子/家庭")

                v4 = view_rows[3]
                self.assertEqual(str(v4["query_date"]), "2026-12-18")
                self.assertEqual(v4["query_hour"], 2)
                self.assertEqual(v4["query_theme"], "溫泉/泡湯")

                observed_themes = {row["query_theme"] for row in view_rows}
                self.assertEqual(observed_themes, set(QUERY_THEME_CATEGORIES))
            finally:
                trans.rollback()

    def test_log_query_event_resilience_never_raises_on_db_error_or_empty_query(self) -> None:
        broken_engine = MagicMock()
        broken_engine.begin.side_effect = RuntimeError("PostgreSQL connection refused")

        stderr_buf = io.StringIO()
        with patch("sys.stderr", stderr_buf):
            res_db_err = log_query_event(
                query_text="想找海景放鬆的地方",
                engine=broken_engine,
            )
            res_empty = log_query_event(
                query_text="   ",
                engine=broken_engine,
            )

        self.assertIsNone(res_db_err)
        self.assertIsNone(res_empty)
        stderr_output = stderr_buf.getvalue()
        self.assertIn("[QueryLogger Warning]", stderr_output)
        self.assertIn("[RuntimeError]", stderr_output)
        self.assertIn("PostgreSQL connection refused", stderr_output)

    def test_production_schema_initialization_idempotency_and_column_types(self) -> None:
        self.assertTrue(init_query_logs_table(self.engine))
        self.assertTrue(init_query_logs_table(self.engine))

        with self.engine.connect() as conn:
            table_cols = dict(
                conn.execute(
                    text(
                        """
                        SELECT column_name, data_type
                        FROM information_schema.columns
                        WHERE table_schema = 'public' AND table_name = :tname;
                        """
                    ),
                    {"tname": QUERY_LOGS_TABLE},
                ).fetchall()
            )
            view_cols = dict(
                conn.execute(
                    text(
                        """
                        SELECT column_name, data_type
                        FROM information_schema.columns
                        WHERE table_schema = 'public' AND table_name = :vname;
                        """
                    ),
                    {"vname": QUERY_LOGS_BI_VIEW},
                ).fetchall()
            )

        self.assertEqual(table_cols.get("created_at"), "timestamp with time zone")
        self.assertEqual(table_cols.get("matched_attraction_ids"), "ARRAY")
        self.assertEqual(table_cols.get("matched_attraction_names"), "ARRAY")
        self.assertEqual(table_cols.get("use_rag"), "boolean")

        self.assertEqual(view_cols.get("query_date"), "date")
        self.assertEqual(view_cols.get("query_hour"), "integer")
        self.assertEqual(view_cols.get("use_rag_flag"), "integer")
        self.assertEqual(view_cols.get("has_hit_flag"), "integer")
        self.assertEqual(view_cols.get("is_error_flag"), "integer")
        self.assertEqual(view_cols.get("total_latency_ms"), "double precision")


if __name__ == "__main__":
    unittest.main()
