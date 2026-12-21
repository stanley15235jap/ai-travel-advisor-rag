import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch
import pandas as pd
import streamlit as st

from src.admin_sync import (
    ACTION_CREATED,
    ACTION_EXISTING,
    DatabaseReadiness,
    SchemaObjectStatus,
    SyncSummary,
    check_database_readiness,
    inspect_and_ensure_schema_objects,
    run_full_sync_pipeline,
    verify_admin_passcode,
)
from src.db import (
    get_admin_sync_passcode,
    get_config_value,
    get_db_config,
    get_engine,
    resolve_default_sslmode,
)


class TestAdminSync(unittest.TestCase):
    def test_sslmode_resolution_database_url_pooler_args_and_secrets_fallback(self) -> None:
        self.assertEqual(resolve_default_sslmode("localhost", ""), "prefer")
        self.assertEqual(resolve_default_sslmode("127.0.0.1", None), "prefer")
        self.assertEqual(
            resolve_default_sslmode("ep-billowing-sky-bi0u2zhv-pooler.c-5.ap-southeast-1.aws.neon.tech", ""),
            "require",
        )
        self.assertEqual(
            resolve_default_sslmode("ep-billowing-sky-bi0u2zhv-pooler.c-5.ap-southeast-1.aws.neon.tech", "verify-full"),
            "verify-full",
        )

        neon_env = {
            "DATABASE_URL": "",
            "DB_HOST": "ep-billowing-sky-bi0u2zhv-pooler.c-5.ap-southeast-1.aws.neon.tech",
            "DB_PORT": "5432",
            "DB_NAME": "tourism",
            "DB_USER": "neondb_owner",
            "DB_PASSWORD": "mock_password",
            "DB_SSLMODE": "",
            "DB_CHANNEL_BINDING": "require",
        }
        with patch.dict(os.environ, neon_env, clear=False):
            cfg = get_db_config()
            self.assertEqual(cfg.sslmode, "require")
            self.assertEqual(cfg.channel_binding, "require")

        url_env = {
            "DATABASE_URL": (
                "postgresql://neondb_owner:mock_pw@ep-billowing-sky-bi0u2zhv-pooler.c-5.ap-southeast-1.aws.neon.tech"
                "/tourism?sslmode=require&channel_binding=require"
            ),
            "DB_SSLMODE": "",
            "DB_CHANNEL_BINDING": "",
        }
        with patch.dict(os.environ, url_env, clear=False):
            url_cfg = get_db_config()
            self.assertEqual(
                url_cfg.host,
                "ep-billowing-sky-bi0u2zhv-pooler.c-5.ap-southeast-1.aws.neon.tech",
            )
            self.assertEqual(url_cfg.user, "neondb_owner")
            self.assertEqual(url_cfg.password, "mock_pw")
            self.assertEqual(url_cfg.database, "tourism")
            self.assertEqual(url_cfg.sslmode, "require")
            self.assertEqual(url_cfg.channel_binding, "require")

        with (
            patch("src.db.create_engine") as mock_create_engine,
            patch("src.db.event.listens_for"),
        ):
            mock_create_engine.return_value = MagicMock()
            get_engine(config=cfg)
            connect_args = mock_create_engine.call_args.kwargs["connect_args"]
            self.assertEqual(connect_args["sslmode"], "require")
            self.assertEqual(connect_args["channel_binding"], "require")
            self.assertIsNone(connect_args["prepare_threshold"])
            self.assertGreaterEqual(connect_args["connect_timeout"], 15)

        with (
            patch.dict(os.environ, {"ADMIN_SYNC_PASSCODE": ""}, clear=False),
            patch.object(st, "secrets", {"ADMIN_SYNC_PASSCODE": "cloud-secret-pass"}),
        ):
            self.assertEqual(get_config_value("ADMIN_SYNC_PASSCODE"), "cloud-secret-pass")
            self.assertEqual(get_admin_sync_passcode(), "cloud-secret-pass")

        broken_secrets = MagicMock()
        broken_secrets.get.side_effect = FileNotFoundError("No secrets.toml")
        with (
            patch.dict(os.environ, {"ADMIN_SYNC_PASSCODE": ""}, clear=False),
            patch.object(st, "secrets", broken_secrets),
        ):
            self.assertEqual(get_config_value("ADMIN_SYNC_PASSCODE", "fallback"), "fallback")

    def test_verify_admin_passcode_security_guards(self) -> None:
        self.assertFalse(verify_admin_passcode("", ""))
        self.assertFalse(verify_admin_passcode(None, "secret123"))
        self.assertFalse(verify_admin_passcode("secret123", ""))
        self.assertFalse(verify_admin_passcode("wrong123", "secret123"))
        self.assertTrue(verify_admin_passcode("secret123", "secret123"))

    def test_check_database_readiness_handles_missing_table_empty_rows_and_unreachable_db(self) -> None:
        missing_table_conn = MagicMock()
        missing_table_conn.execute.return_value.scalar_one.return_value = False
        missing_engine = MagicMock()
        missing_engine.connect.return_value.__enter__.return_value = missing_table_conn

        r_missing = check_database_readiness(missing_engine)
        self.assertTrue(r_missing.reachable)
        self.assertFalse(r_missing.has_attractions_table)
        self.assertEqual(r_missing.attractions_count, 0)
        self.assertFalse(r_missing.is_ready)

        empty_conn = MagicMock()
        res_table_exists = MagicMock()
        res_table_exists.scalar_one.return_value = True
        res_col_exists = MagicMock()
        res_col_exists.scalar_one.return_value = True
        res_counts = MagicMock()
        res_counts.fetchone.return_value = (0, 0)
        empty_conn.execute.side_effect = [res_table_exists, res_col_exists, res_counts]
        empty_engine = MagicMock()
        empty_engine.connect.return_value.__enter__.return_value = empty_conn

        r_empty = check_database_readiness(empty_engine)
        self.assertTrue(r_empty.reachable)
        self.assertTrue(r_empty.has_attractions_table)
        self.assertEqual(r_empty.attractions_count, 0)
        self.assertFalse(r_empty.is_ready)

        broken_engine = MagicMock()
        broken_engine.connect.side_effect = RuntimeError("Connection timed out")
        r_broken = check_database_readiness(broken_engine)
        self.assertFalse(r_broken.reachable)
        self.assertFalse(r_broken.is_ready)
        self.assertIn("RuntimeError", r_broken.error_detail or "")

    def test_inspect_and_ensure_schema_objects_reports_created_for_blank_db(self) -> None:
        mock_conn = MagicMock()
        mock_conn.execute.return_value.scalar_one.return_value = False
        mock_engine = MagicMock()
        mock_engine.begin.return_value.__enter__.return_value = mock_conn
        mock_engine.connect.return_value.__enter__.return_value = mock_conn

        with (
            patch("src.admin_sync.ensure_embedding_column") as mock_emb_col,
            patch("src.admin_sync.create_bi_view") as mock_bi_v1,
            patch("src.admin_sync.ensure_hnsw_index") as mock_hnsw,
        ):
            statuses = inspect_and_ensure_schema_objects(engine=mock_engine, embedding_dim=384)

        self.assertEqual(len(statuses), 9)
        self.assertTrue(all(item.action == ACTION_CREATED for item in statuses))
        self.assertEqual(
            [item.object_name for item in statuses],
            [
                "public.attractions",
                "public.attractions.embedding",
                "public.idx_attractions_city",
                "public.query_logs",
                "public.idx_query_logs_created_at",
                "public.idx_query_logs_status",
                "public.vw_attractions_bi",
                "public.vw_query_logs_bi",
                "public.idx_attractions_embedding_hnsw",
            ],
        )
        mock_emb_col.assert_called_once_with(mock_engine, expected_dim=384)
        mock_bi_v1.assert_called_once_with(mock_engine)
        mock_hnsw.assert_called_once_with(mock_engine)

    def test_full_sync_pipeline_executes_4_stages_in_order_without_touching_live_resources(self) -> None:
        call_order: list[str] = []

        def fake_ensure_ext(engine):
            call_order.append("stage1_vector_extension")
            return ACTION_CREATED

        def fake_ensure_schema(engine, embedding_dim, progress_callback=None):
            call_order.append("stage2_schema_objects")
            items = [
                SchemaObjectStatus("資料表", "public.attractions", ACTION_CREATED),
                SchemaObjectStatus("向量欄位", "public.attractions.embedding", ACTION_CREATED),
                SchemaObjectStatus("索引", "public.idx_attractions_city", ACTION_CREATED),
                SchemaObjectStatus("資料表", "public.query_logs", ACTION_CREATED),
                SchemaObjectStatus("索引", "public.idx_query_logs_created_at", ACTION_CREATED),
                SchemaObjectStatus("索引", "public.idx_query_logs_status", ACTION_CREATED),
                SchemaObjectStatus("檢視表", "public.vw_attractions_bi", ACTION_CREATED),
                SchemaObjectStatus("檢視表", "public.vw_query_logs_bi", ACTION_CREATED),
                SchemaObjectStatus("向量索引", "public.idx_attractions_embedding_hnsw", ACTION_EXISTING),
            ]
            if progress_callback:
                for it in items:
                    progress_callback(it)
            return items

        def fake_token(session):
            call_order.append("stage3_tdx_token")
            return "mock_token"

        def fake_fetch(session, access_token, progress_callback=None):
            call_order.append("stage3_tdx_fetch")
            return [
                {
                    "AttractionID": "T01",
                    "AttractionName": "測試海灘",
                    "Description": "美麗海岸景點",
                    "PostalAddress": {"City": "宜蘭縣", "Town": "蘇澳鎮"},
                    "PositionLat": 24.58,
                    "PositionLon": 121.87,
                }
            ]

        def fake_clean(raw_records, output_csv_path=None):
            call_order.append("stage3_clean_transform")
            df = pd.DataFrame(
                [
                    {
                        "id": "T01",
                        "name": "測試海灘",
                        "city": "宜蘭縣",
                        "town": "蘇澳鎮",
                        "description": "美麗海岸景點",
                        "latitude": 24.58,
                        "longitude": 121.87,
                        "traffic_info": "",
                        "parking_info": "",
                        "fee_info": "",
                        "service_time": "",
                        "tags": "",
                        "website_url": "",
                    }
                ]
            )
            if output_csv_path is not None:
                Path(output_csv_path).parent.mkdir(parents=True, exist_ok=True)
                df.to_csv(output_csv_path, index=False, encoding="utf-8-sig")
            return df

        def fake_upsert(engine, records, ensure_table=False, progress_callback=None):
            call_order.append("stage3_db_upsert")
            return len(records)

        def fake_embed(engine, model, log_progress=True, progress_callback=None):
            call_order.append("stage4_embed_pending")
            return 1

        def fake_hnsw(engine):
            call_order.append("stage4_confirm_hnsw")

        mock_engine = MagicMock()
        mock_conn = MagicMock()
        mock_conn.execute.return_value.scalar_one.return_value = 1
        mock_engine.connect.return_value.__enter__.return_value = mock_conn
        mock_model = MagicMock()
        mock_model.get_embedding_dimension.return_value = 384

        with tempfile.TemporaryDirectory() as tmpdir:
            raw_path = Path(tmpdir) / "raw" / "attractions.json"
            csv_path = Path(tmpdir) / "processed" / "clean_attractions.csv"
            with (
                patch("src.admin_sync.ensure_vector_extension", side_effect=fake_ensure_ext),
                patch("src.admin_sync.inspect_and_ensure_schema_objects", side_effect=fake_ensure_schema),
                patch("src.admin_sync.get_access_token", side_effect=fake_token),
                patch("src.admin_sync.fetch_all_attractions", side_effect=fake_fetch),
                patch("src.admin_sync.transform_attractions_records", side_effect=fake_clean),
                patch("src.admin_sync.upsert_attractions_records", side_effect=fake_upsert),
                patch("src.admin_sync.embed_pending_attractions", side_effect=fake_embed),
                patch("src.admin_sync.ensure_hnsw_index", side_effect=fake_hnsw),
            ):
                summary = run_full_sync_pipeline(
                    engine=mock_engine,
                    model=mock_model,
                    raw_json_path=raw_path,
                    clean_csv_path=csv_path,
                )

            self.assertTrue(raw_path.exists())
            self.assertTrue(csv_path.exists())

        self.assertEqual(
            call_order,
            [
                "stage1_vector_extension",
                "stage2_schema_objects",
                "stage3_tdx_token",
                "stage3_tdx_fetch",
                "stage3_clean_transform",
                "stage3_db_upsert",
                "stage4_embed_pending",
                "stage4_confirm_hnsw",
            ],
        )
        mock_engine.dispose.assert_called_once()
        self.assertIsInstance(summary, SyncSummary)
        self.assertEqual(summary.extension_action, ACTION_CREATED)
        self.assertEqual(len(summary.schema_objects), 9)
        self.assertEqual(summary.downloaded_count, 1)
        self.assertEqual(summary.upserted_count, 1)
        self.assertEqual(summary.newly_embedded_count, 1)


if __name__ == "__main__":
    unittest.main()
