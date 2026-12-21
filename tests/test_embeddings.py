import unittest
import numpy as np
from sqlalchemy import text

from src.db import get_embedding_config, get_engine
from src.embed_attractions import (
    HNSW_INDEX_NAME,
    compose_attraction_text,
    detect_device,
    embed_pending_attractions,
    encode_texts,
    ensure_embedding_column,
    ensure_hnsw_index,
    load_embedding_model,
)


class TestEmbeddings(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.cfg = get_embedding_config()
        cls.engine = get_engine()
        cls.device = detect_device()
        cls.model = load_embedding_model(cls.cfg.model_name, cls.device)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.engine.dispose()

    def test_compose_attraction_text_omits_empty_tags_and_formats_cleanly(self) -> None:
        with_tags = compose_attraction_text(
            name="太平山國家森林遊樂區",
            city="宜蘭縣",
            town="大同鄉",
            tags="賞楓, 雲海",
            description="高山森林與溫泉",
        )
        self.assertEqual(
            with_tags,
            "景點名稱：太平山國家森林遊樂區｜縣市：宜蘭縣 大同鄉｜標籤：賞楓, 雲海｜介紹：高山森林與溫泉",
        )

        without_tags = compose_attraction_text(
            name="文臺寶塔",
            city="金門縣",
            town="金城鎮",
            tags="",
            description="明代花崗岩寶塔",
        )
        self.assertEqual(
            without_tags,
            "景點名稱：文臺寶塔｜縣市：金門縣 金城鎮｜介紹：明代花崗岩寶塔",
        )
        self.assertNotIn("標籤：", without_tags)

        none_tags_no_town = compose_attraction_text(
            name="測試景點",
            city="臺北市",
            town=None,
            tags=None,
            description="市區景點介紹",
        )
        self.assertEqual(
            none_tags_no_town,
            "景點名稱：測試景點｜縣市：臺北市｜介紹：市區景點介紹",
        )

    def test_model_max_seq_length_dimension_and_l2_normalization(self) -> None:
        self.assertEqual(self.cfg.embedding_dim, 384)
        self.assertEqual(self.model.max_seq_length, 128)
        self.assertIn(self.device, ("cpu", "cuda"))

        sample_texts = [
            "景點名稱：太平山國家森林遊樂區｜縣市：宜蘭縣 大同鄉｜標籤：賞楓, 雲海｜介紹：蹦蹦車與高山湖泊",
            "景點名稱：高美濕地｜縣市：臺中市 清水區｜介紹：夕陽海景與潮間帶木棧道",
        ]
        vectors = encode_texts(self.model, sample_texts, batch_size=2)
        self.assertEqual(vectors.shape, (2, 384))

        norms = np.linalg.norm(vectors, axis=1)
        np.testing.assert_allclose(norms, np.ones(2), rtol=1e-5, atol=1e-5)

    def test_resumable_batch_write_and_dimension_guard(self) -> None:
        test_table = "_test_attractions_embed_fixture"
        sentinel_vec = np.zeros(384, dtype=np.float32)
        sentinel_vec[0] = 1.0
        sentinel_literal = "[" + ",".join(f"{v:.6f}" for v in sentinel_vec.tolist()) + "]"

        try:
            with self.engine.begin() as conn:
                conn.execute(text(f"DROP TABLE IF EXISTS {test_table};"))
                conn.execute(
                    text(
                        f"""
                        CREATE TABLE {test_table} (
                            id TEXT PRIMARY KEY,
                            name TEXT NOT NULL,
                            city TEXT,
                            town TEXT,
                            tags TEXT,
                            description TEXT
                        );
                        """
                    )
                )

            ensure_embedding_column(self.engine, expected_dim=384, table_name=test_table)

            with self.assertRaises(ValueError):
                ensure_embedding_column(self.engine, expected_dim=1024, table_name=test_table)

            with self.engine.begin() as conn:
                conn.execute(
                    text(
                        f"""
                        INSERT INTO {test_table} (id, name, city, town, tags, description, embedding)
                        VALUES
                            ('e1', '既有向量景點', '臺北市', '信義區', '', '已完成向量化', CAST(:vec AS vector)),
                            ('e2', '待補向量景點一', '宜蘭縣', '礁溪鄉', '溫泉', '碳酸氫鈉溫泉泡湯', NULL),
                            ('e3', '待補向量景點二', '花蓮縣', '秀林鄉', NULL, '峽谷步道與溪流景觀', NULL);
                        """
                    ),
                    {"vec": sentinel_literal},
                )

            processed_first = embed_pending_attractions(
                self.engine,
                self.model,
                batch_size=1,
                table_name=test_table,
                log_progress=False,
            )
            self.assertEqual(processed_first, 2)

            processed_second = embed_pending_attractions(
                self.engine,
                self.model,
                batch_size=1,
                table_name=test_table,
                log_progress=False,
            )
            self.assertEqual(processed_second, 0)

            with self.engine.connect() as conn:
                total, embedded = conn.execute(
                    text(f"SELECT COUNT(*), COUNT(embedding) FROM {test_table};")
                ).fetchone()
                e1_vec_text = conn.execute(
                    text(f"SELECT embedding::text FROM {test_table} WHERE id = 'e1';")
                ).scalar_one()

            self.assertEqual(total, 3)
            self.assertEqual(embedded, 3)
            self.assertTrue(e1_vec_text.startswith("[1,0,0"))
        finally:
            with self.engine.begin() as conn:
                conn.execute(text(f"DROP TABLE IF EXISTS {test_table};"))

    def test_production_database_embedding_completeness_and_hnsw_index(self) -> None:
        ensure_embedding_column(self.engine, expected_dim=self.cfg.embedding_dim)
        ensure_hnsw_index(self.engine)

        with self.engine.connect() as conn:
            total, embedded_count = conn.execute(
                text("SELECT COUNT(*) AS total, COUNT(embedding) AS embedded_count FROM attractions;")
            ).fetchone()
            dims_rows = conn.execute(
                text(
                    "SELECT id, name, vector_dims(embedding) AS dim "
                    "FROM attractions WHERE embedding IS NOT NULL LIMIT 3;"
                )
            ).fetchall()
            idx_exists = conn.execute(
                text(
                    "SELECT 1 FROM pg_indexes "
                    "WHERE schemaname = 'public' AND tablename = 'attractions' AND indexname = :idx;"
                ),
                {"idx": HNSW_INDEX_NAME},
            ).fetchone()

        self.assertEqual(total, 5946)
        self.assertEqual(embedded_count, 5946)
        self.assertEqual(len(dims_rows), 3)
        for _, _, dim in dims_rows:
            self.assertEqual(dim, 384)
        self.assertIsNotNone(idx_exists)


if __name__ == "__main__":
    unittest.main()
