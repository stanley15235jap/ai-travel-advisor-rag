import io
import json
import os
from pathlib import Path
import tempfile
from typing import Any
import unittest
from unittest.mock import patch
import streamlit as st
from streamlit.runtime.forward_msg_queue import ForwardMsgQueue
from streamlit.testing.v1 import AppTest

from src.admin_sync import DatabaseReadiness, SchemaObjectStatus, SyncSummary
from src.db import dispose_shared_engine
from src.map_builder import (
    CORE_LAYER_ID,
    MAX_MAP_ZOOM,
    MIN_MAP_ZOOM,
    build_attractions_deck,
    compute_map_view_state,
    format_attraction_address,
    load_street_address_map,
    prepare_map_points,
    resolve_map_selection,
)
from src.semantic_search import get_cached_embedding_model

PROJECT_ROOT = Path(__file__).resolve().parent.parent
APP_PATH = PROJECT_ROOT / "app.py"

MOCK_RAG_ANSWER = (
    "### 推薦景點與推薦原因\n推薦前往內埤海灘看海放鬆。\n\n"
    "### 交通建議\n可搭乘國光客運前往南方澳。\n\n"
    "### 門票／預算與注意事項\n門票資料未提供，建議準備交通與餐飲預算。\n\n"
    "### 一日或半日遊順遊建議\n上午走訪南方澳漁港，下午於內埤海灘散步。"
)


class TestStreamlitApp(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        get_cached_embedding_model()

    @classmethod
    def tearDownClass(cls) -> None:
        dispose_shared_engine()

    def setUp(self) -> None:
        st.cache_data.clear()
        self._log_patcher = patch("src.query_logger.log_query_event", return_value=1)
        self.mock_log_query = self._log_patcher.start()
        self.addCleanup(self._log_patcher.stop)

    def test_map_builder_portrait_zoom_text_layer_sdf_and_rank_labels(self) -> None:
        self.assertEqual(MIN_MAP_ZOOM, 7.1)
        self.assertEqual(MAX_MAP_ZOOM, 13.8)

        sample_results = [
            {
                "id": "A01",
                "name": "淡水漁人碼頭",
                "city": "新北市",
                "town": "淡水區",
                "latitude": 25.1832,
                "longitude": 121.4106,
                "similarity": 0.8923,
            },
            {
                "id": "A02",
                "name": "八里左岸公園",
                "city": "新北市",
                "town": "八里區",
                "latitude": 25.1621,
                "longitude": 121.4328,
                "similarity": 0.8510,
            },
            {
                "id": "A03",
                "name": "無座標景點",
                "city": "新北市",
                "town": "瑞芳區",
                "latitude": None,
                "longitude": None,
                "similarity": 0.8100,
            },
        ]
        points = prepare_map_points(sample_results)
        self.assertEqual(len(points), 2)
        self.assertEqual(points[0]["id"], "A01")
        self.assertEqual(points[0]["rank"], 1)
        self.assertEqual(points[0]["rank_label"], "#1")
        self.assertEqual(points[0]["core_radius"], 13)
        self.assertEqual(points[0]["fill_color"], [255, 196, 0, 242])
        self.assertEqual(points[1]["id"], "A02")
        self.assertEqual(points[1]["rank"], 2)
        self.assertEqual(points[1]["rank_label"], "#2")
        self.assertEqual(points[1]["core_radius"], 10)
        self.assertEqual(points[1]["fill_color"], [0, 240, 255, 228])

        local_view = compute_map_view_state(points)
        self.assertGreaterEqual(local_view.zoom, 12.0)
        self.assertLessEqual(local_view.zoom, MAX_MAP_ZOOM)

        main_island_points = prepare_map_points(
            [
                {"name": "基隆", "city": "基隆市", "latitude": 25.15, "longitude": 121.75, "similarity": 0.9},
                {"name": "墾丁", "city": "屏東縣", "latitude": 21.95, "longitude": 120.80, "similarity": 0.8},
            ]
        )
        main_island_view = compute_map_view_state(main_island_points)
        self.assertGreaterEqual(main_island_view.zoom, 7.55)
        self.assertLessEqual(main_island_view.zoom, 8.0)

        offshore_points = prepare_map_points(
            [
                {"name": "基隆", "city": "基隆市", "latitude": 25.15, "longitude": 121.75, "similarity": 0.9},
                {"name": "墾丁", "city": "屏東縣", "latitude": 21.95, "longitude": 120.80, "similarity": 0.8},
                {"name": "金門", "city": "金門縣", "latitude": 24.45, "longitude": 118.32, "similarity": 0.7},
            ]
        )
        offshore_view = compute_map_view_state(offshore_points)
        self.assertGreaterEqual(offshore_view.zoom, MIN_MAP_ZOOM)
        self.assertLessEqual(offshore_view.zoom, 7.55)

        single_view = compute_map_view_state(points[:1])
        self.assertGreaterEqual(single_view.zoom, 13.0)
        self.assertLessEqual(single_view.zoom, MAX_MAP_ZOOM)

        deck = build_attractions_deck(points)
        deck_dict = json.loads(deck.to_json())
        self.assertEqual(len(deck_dict["layers"]), 3)

        glow_layer, core_layer, text_layer = deck_dict["layers"]
        self.assertEqual(glow_layer["@@type"], "ScatterplotLayer")
        self.assertEqual(glow_layer["radiusUnits"], "pixels")
        self.assertFalse(glow_layer["pickable"])

        self.assertEqual(core_layer["@@type"], "ScatterplotLayer")
        self.assertEqual(core_layer["id"], CORE_LAYER_ID)
        self.assertEqual(core_layer["radiusUnits"], "pixels")
        self.assertTrue(core_layer["pickable"])

        self.assertEqual(text_layer["@@type"], "TextLayer")
        self.assertFalse(text_layer["pickable"])
        self.assertEqual(text_layer["fontSettings"], {"sdf": True})
        self.assertTrue(text_layer["background"])
        self.assertEqual(text_layer["getPixelOffset"], [15, 0])
        self.assertEqual(text_layer["sizeUnits"], "pixels")
        self.assertEqual(text_layer["getTextAnchor"], "start")

    def test_address_fallback_and_map_selection_anti_reopen_state_machine(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            sample_json = Path(tmpdir) / "attractions.json"
            sample_json.write_text(
                json.dumps(
                    [
                        {
                            "AttractionID": "ID_1",
                            "PostalAddress": {"City": "宜蘭縣", "Town": "大同鄉", "StreetAddress": "太平巷58之1號"},
                        },
                        {
                            "AttractionID": "ID_2",
                            "PostalAddress": {"City": "宜蘭縣", "Town": "蘇澳鎮", "StreetAddress": ""},
                        },
                    ],
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            addr_map = load_street_address_map(sample_json)
            self.assertEqual(addr_map, {"ID_1": "太平巷58之1號"})

        self.assertEqual(load_street_address_map(Path("non_existent_raw_file.json")), {})

        with_street = format_attraction_address(
            {"id": "ID_1", "city": "宜蘭縣", "town": "大同鄉", "latitude": 24.5, "longitude": 121.5},
            addr_map,
        )
        self.assertEqual(with_street, "宜蘭縣 大同鄉 太平巷58之1號")

        without_street = format_attraction_address(
            {"id": "ID_2", "city": "宜蘭縣", "town": "蘇澳鎮", "latitude": 24.5823, "longitude": 121.8731},
            addr_map,
        )
        self.assertIn("宜蘭縣 蘇澳鎮", without_street)
        self.assertIn("24.58230, 121.87310", without_street)

        ctx = ("想找海景", "不限縣市", 5)
        empty_event = {"selection": {"indices": {}, "objects": {}}}
        rank0, tok0 = resolve_map_selection(empty_event, ctx, None)
        self.assertIsNone(rank0)
        self.assertIsNone(tok0)

        click_rank2_event = {
            "selection": {
                "indices": {CORE_LAYER_ID: [1]},
                "objects": {CORE_LAYER_ID: [{"id": "A02", "rank": 2}]},
            }
        }
        rank1, tok1 = resolve_map_selection(click_rank2_event, ctx, tok0)
        self.assertEqual(rank1, 2)
        self.assertIsNotNone(tok1)

        rank_after_close_rerun, tok_after_close = resolve_map_selection(click_rank2_event, ctx, tok1)
        self.assertIsNone(rank_after_close_rerun)
        self.assertEqual(tok_after_close, tok1)

        click_rank4_event = {
            "selection": {
                "indices": {CORE_LAYER_ID: [3]},
                "objects": {CORE_LAYER_ID: [{"id": "A04", "rank": 4}]},
            }
        }
        rank_switch, tok_switch = resolve_map_selection(click_rank4_event, ctx, tok_after_close)
        self.assertEqual(rank_switch, 4)
        self.assertNotEqual(tok_switch, tok1)

        rank_deselect, tok_deselect = resolve_map_selection(empty_event, ctx, tok_switch)
        self.assertIsNone(rank_deselect)
        self.assertIsNone(tok_deselect)

        rank_reclick, _ = resolve_map_selection(click_rank4_event, ctx, tok_deselect)
        self.assertEqual(rank_reclick, 4)

    def test_initial_load_hides_top_banner_and_status_dialog_opens_and_closes_cleanly(self) -> None:
        at = AppTest.from_file(str(APP_PATH), default_timeout=60).run()
        self.assertFalse(at.exception)
        self.assertEqual(at.title[0].value, "AI 旅遊顧問與觀光分析平台")

        initial_html = "\n".join(el.value for el in at.html)
        self.assertNotIn("SYSTEM ONLINE", initial_html)
        self.assertIn("17px", initial_html)
        self.assertIn("1.65", initial_html)

        status_btn = at.button(key="hud_status_btn")
        self.assertEqual(status_btn.label, "系統規格與狀態")
        self.assertEqual(self.mock_log_query.call_count, 0)

        at.button(key="hud_status_btn").click().run()
        self.assertFalse(at.exception)
        dialog_open_html = "\n".join(el.value for el in at.html)
        self.assertIn("SYSTEM ONLINE", dialog_open_html)
        self.assertIn("PGVECTOR HNSW 384D", dialog_open_html)

        at.button(key="close_hud_dialog_btn").click().run()
        self.assertFalse(at.exception)
        after_close_html = "\n".join(el.value for el in at.html)
        self.assertNotIn("SYSTEM ONLINE", after_close_html)

        at.slider(key="top_k_slider").set_value(4).run()
        self.assertFalse(at.exception)
        after_rerun_html = "\n".join(el.value for el in at.html)
        self.assertNotIn("SYSTEM ONLINE", after_rerun_html)

    def test_slim_reference_cards_and_detail_dialog_open_close_without_reopen(self) -> None:
        with patch(
            "src.rag_advisor.call_gemini_generate",
            return_value=(MOCK_RAG_ANSWER, "gemini-3.5-flash"),
        ) as mock_llm:
            at = AppTest.from_file(str(APP_PATH), default_timeout=60).run()
            at.text_input(key="query_input").set_value("想找海景放鬆的地方")
            at.button(key="search_btn").click().run()

            self.assertFalse(at.exception)
            self.assertEqual(mock_llm.call_count, 1)
            self.assertEqual(self.mock_log_query.call_count, 1)

            subheaders = [sh.value for sh in at.subheader]
            self.assertIn("向量檢索參考來源 (pgvector Top K)", subheaders)

            self.assertEqual(len(at.main.expander), 0)
            self.assertEqual(len(at.sidebar.expander), 1)
            scroll_list = at.container(key="hud_list_scroll")
            self.assertIsNotNone(scroll_list)

            for rank in range(1, 6):
                detail_btn = at.button(key=f"detail_btn_{rank}")
                self.assertEqual(detail_btn.label, "查看詳情")

            nav_buttons = at.link_button
            self.assertEqual(len(nav_buttons), 5)
            for nav_btn in nav_buttons:
                self.assertEqual(nav_btn.value, "開啟 Google Maps 導航")
                self.assertTrue(nav_btn.url.startswith("https://www.google.com/maps/"))

            before_dialog_md = "\n".join(md.value for md in at.markdown)
            self.assertNotIn("**完整景點介紹**", before_dialog_md)

            at.button(key="detail_btn_1").click().run()
            self.assertFalse(at.exception)
            open_dialog_md = "\n".join(md.value for md in at.markdown)
            self.assertIn("**完整景點介紹**", open_dialog_md)
            self.assertIn("**開放時間**", open_dialog_md)
            self.assertIn("**門票收費**", open_dialog_md)
            self.assertIn("**交通資訊**", open_dialog_md)
            self.assertIn("**停車資訊**", open_dialog_md)
            self.assertIn("縣市鄉鎮與地址", open_dialog_md)
            self.assertEqual(len(at.link_button), 6)

            at.button(key="close_attraction_dialog_btn").click().run()
            self.assertFalse(at.exception)
            closed_dialog_md = "\n".join(md.value for md in at.markdown)
            self.assertNotIn("**完整景點介紹**", closed_dialog_md)
            self.assertEqual(len(at.link_button), 5)

            at.checkbox(key="enable_rag").uncheck().run()
            self.assertFalse(at.exception)
            after_toggle_md = "\n".join(md.value for md in at.markdown)
            self.assertNotIn("**完整景點介紹**", after_toggle_md)
            self.assertEqual(self.mock_log_query.call_count, 2)

    def test_sidebar_example_button_city_zoom_focus_and_dynamic_top_k_refresh(self) -> None:
        with patch(
            "src.rag_advisor.call_gemini_generate",
            return_value=(MOCK_RAG_ANSWER, "gemini-3.5-flash"),
        ):
            at = AppTest.from_file(str(APP_PATH), default_timeout=60).run()
            at.button(key="example_sunset").click().run()

            self.assertFalse(at.exception)
            self.assertEqual(at.text_input(key="query_input").value, "看夕陽吹海風、不用開車")
            self.assertEqual(at.selectbox(key="city_filter").value, "新北市")
            self.assertEqual(at.metric[0].value, "5 筆")

            city_deck_spec = json.loads(at.get("deck_gl_json_chart")[0].proto.json)
            self.assertGreaterEqual(city_deck_spec["initialViewState"]["zoom"], 10.3)

            at.slider(key="top_k_slider").set_value(3).run()
            self.assertFalse(at.exception)
            self.assertEqual(at.metric[0].value, "3 筆")
            self.assertEqual(len(at.link_button), 3)
            self.assertEqual(at.button(key="detail_btn_3").label, "查看詳情")

    def test_gemini_api_error_displays_full_error_logs_error_and_keeps_map_and_cards(self) -> None:
        api_error = RuntimeError("403 PERMISSION_DENIED: API key not valid. Please pass a valid API key.")
        stderr_buf = io.StringIO()
        with (
            patch("src.rag_advisor.call_gemini_generate", side_effect=api_error),
            patch("sys.stderr", stderr_buf),
        ):
            at = AppTest.from_file(str(APP_PATH), default_timeout=60).run()
            at.text_input(key="query_input").set_value("適合親子同樂的森林步道")
            at.button(key="search_btn").click().run()

        self.assertFalse(at.exception)
        self.assertEqual(len(at.error), 1)
        self.assertIn("[RuntimeError]", at.error[0].value)
        self.assertEqual(len(at.get("deck_gl_json_chart")), 1)
        self.assertEqual(len(at.link_button), 5)
        self.assertEqual(self.mock_log_query.call_count, 1)
        self.assertEqual(self.mock_log_query.call_args_list[0].kwargs["status"], "error")

    def test_enter_key_on_search_input_triggers_search_without_button_click(self) -> None:
        at = AppTest.from_file(str(APP_PATH), default_timeout=60).run()
        at.checkbox(key="enable_rag").uncheck().run()
        at.text_input(key="query_input").set_value("台南古蹟老街").run()

        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["active_query"], "台南古蹟老街")
        self.assertEqual(at.metric[0].value, "5 筆")
        self.assertEqual(len(at.link_button), 5)
        self.assertEqual(len(at.get("download_button")), 0)
        self.assertEqual(self.mock_log_query.call_count, 1)

        at.text_input(key="query_input").set_value("   ").run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["active_query"], "台南古蹟老街")
        self.assertEqual(len(at.warning), 0)
        self.assertEqual(self.mock_log_query.call_count, 1)

    def test_rag_cache_hit_prints_terminal_notice_without_calling_gemini_again(self) -> None:
        stdout_buf = io.StringIO()
        with (
            patch(
                "src.rag_advisor.call_gemini_generate",
                return_value=(MOCK_RAG_ANSWER, "gemini-3.5-flash"),
            ) as mock_llm,
            patch("sys.stdout", stdout_buf),
        ):
            at = AppTest.from_file(str(APP_PATH), default_timeout=60).run()
            at.text_input(key="query_input").set_value("想找海景放鬆的地方")
            at.button(key="search_btn").click().run()
            self.assertFalse(at.exception)
            self.assertEqual(mock_llm.call_count, 1)
            self.assertNotIn("[RAG Cache Hit]", stdout_buf.getvalue())

            at.checkbox(key="enable_rag").uncheck().run()
            at.checkbox(key="enable_rag").check().run()

        self.assertFalse(at.exception)
        self.assertEqual(mock_llm.call_count, 1)
        terminal_output = stdout_buf.getvalue()
        self.assertIn("[RAG Cache Hit] 使用快取結果（未重新呼叫 Gemini API）", terminal_output)
        self.assertIn("想找海景放鬆的地方", terminal_output)
        self.assertEqual(len(at.get("download_button")), 1)

    def test_empty_query_submission_shows_validation_warning(self) -> None:
        at = AppTest.from_file(str(APP_PATH), default_timeout=60).run()
        at.text_input(key="query_input").set_value("   ")
        at.button(key="search_btn").click().run()

        self.assertFalse(at.exception)
        self.assertEqual(len(at.warning), 1)
        self.assertEqual(self.mock_log_query.call_count, 0)

    def test_uninitialized_empty_database_degrades_gracefully_without_crashing(self) -> None:
        empty_readiness = DatabaseReadiness(
            reachable=True,
            has_attractions_table=False,
            attractions_count=0,
            embedded_count=0,
            is_ready=False,
            error_detail=None,
        )
        with patch("src.admin_sync.check_database_readiness", return_value=empty_readiness):
            at = AppTest.from_file(str(APP_PATH), default_timeout=60).run()

        self.assertFalse(at.exception)
        city_box = at.selectbox(key="city_filter")
        self.assertEqual(city_box.options, ["不限縣市"])
        all_info = "\n".join(inf.value for inf in at.info)
        self.assertIn("資料同步管理（Admin）", all_info)
        self.assertIsNotNone(at.button(key="admin_sync_btn"))

    def test_admin_sync_clears_results_immediately_mid_sync_and_restores_rag_on_next_search(self) -> None:
        fake_summary = SyncSummary(
            extension_action="已存在",
            schema_objects=[
                SchemaObjectStatus("資料表", "public.attractions", "本次新建"),
                SchemaObjectStatus("檢視表", "public.vw_attractions_bi", "本次新建"),
            ],
            downloaded_count=5946,
            cleaned_count=5946,
            upserted_count=5946,
            newly_embedded_count=5946,
            total_in_db=5946,
            elapsed_seconds=12.5,
        )
        captured_deltas: list[Any] = []
        mid_sync_state: dict[str, Any] = {}
        tracked_results_slot: list[tuple[int, int]] = []

        def record_delta(msg: Any) -> None:
            if msg.HasField("delta"):
                captured_deltas.append(msg)

        def fake_sync_pipeline(**_kwargs: Any) -> SyncSummary:
            target_slot = tracked_results_slot[0]
            mid_deltas = list(captured_deltas)
            results_slot_cleared = any(
                tuple(m.metadata.delta_path) == target_slot
                and m.delta.WhichOneof("type") == "new_element"
                and m.delta.new_element.HasField("empty")
                for m in mid_deltas
            )
            results_slot_children = [
                tuple(m.metadata.delta_path)
                for m in mid_deltas
                if len(m.metadata.delta_path) > 2 and tuple(m.metadata.delta_path[:2]) == target_slot
            ]
            mid_sync_state["results_slot_cleared"] = results_slot_cleared
            mid_sync_state["results_slot_children"] = results_slot_children
            return fake_summary

        ForwardMsgQueue.on_before_enqueue_msg(record_delta)
        try:
            with (
                patch.dict(os.environ, {"ADMIN_SYNC_PASSCODE": "unit_test_admin_pwd"}, clear=False),
                patch(
                    "src.rag_advisor.call_gemini_generate",
                    return_value=(MOCK_RAG_ANSWER, "gemini-3.5-flash"),
                ),
                patch("src.admin_sync.run_full_sync_pipeline", side_effect=fake_sync_pipeline) as mock_sync,
            ):
                at = AppTest.from_file(str(APP_PATH), default_timeout=60).run()
                self.assertFalse(at.exception)
                self.assertTrue(at.button(key="admin_sync_btn").disabled)

                at.selectbox(key="city_filter").select("新北市").run()
                at.slider(key="top_k_slider").set_value(3).run()
                captured_deltas.clear()
                at.text_input(key="query_input").set_value("看夕陽吹海風")
                at.button(key="search_btn").click().run()
                self.assertFalse(at.exception)
                self.assertEqual(len(at.metric), 3)
                self.assertEqual(len(at.get("download_button")), 1)
                self.assertEqual(len(at.get("deck_gl_json_chart")), 1)
                self.assertEqual(len(at.link_button), 3)
                below_search_slots = sorted(
                    {
                        m.metadata.delta_path[1]
                        for m in captured_deltas
                        if len(m.metadata.delta_path) >= 2
                        and m.metadata.delta_path[0] == 0
                        and m.metadata.delta_path[1] >= 3
                    }
                )
                self.assertEqual(len(below_search_slots), 2)
                tracked_results_slot.append((0, below_search_slots[1]))

                at.text_input(key="admin_passcode_input").set_value("wrong_pwd").run()
                self.assertFalse(at.exception)
                self.assertTrue(at.button(key="admin_sync_btn").disabled)
                self.assertEqual(mock_sync.call_count, 0)

                at.text_input(key="admin_passcode_input").set_value("unit_test_admin_pwd").run()
                self.assertFalse(at.exception)
                self.assertFalse(at.button(key="admin_sync_btn").disabled)

                captured_deltas.clear()
                at.button(key="admin_sync_btn").click().run()
                self.assertFalse(at.exception)
                self.assertEqual(mock_sync.call_count, 1)
                self.assertEqual(
                    mid_sync_state,
                    {"results_slot_cleared": True, "results_slot_children": []},
                )
                self.assertEqual(at.text_input(key="query_input").value, "")
                self.assertEqual(at.session_state["active_query"], "")
                self.assertEqual(at.selectbox(key="city_filter").value, "不限縣市")
                self.assertEqual(at.slider(key="top_k_slider").value, 5)
                self.assertTrue(at.checkbox(key="enable_rag").value)
                self.assertEqual(len(at.metric), 0)
                self.assertEqual(len(at.get("download_button")), 0)
                self.assertEqual(len(at.get("deck_gl_json_chart")), 0)
                self.assertEqual(len(at.link_button), 0)
                self.assertEqual(len(at.info), 0)
                success_texts = "\n".join(s.value for s in at.success)
                self.assertIn("5,946", success_texts)

                at.text_input(key="query_input").set_value("適合親子同樂的森林步道")
                at.button(key="search_btn").click().run()
                self.assertFalse(at.exception)
                self.assertEqual(at.session_state["active_query"], "適合親子同樂的森林步道")
                self.assertEqual(len(at.success), 0)
                self.assertEqual(len(at.metric), 3)
                self.assertEqual(len(at.get("download_button")), 1)
                rag_md = "\n".join(m.value for m in at.container(key="hud_rag_panel").markdown)
                self.assertIn("推薦景點與推薦原因", rag_md)
                self.assertEqual(len(at.get("deck_gl_json_chart")), 1)
                self.assertEqual(len(at.link_button), 5)
        finally:
            ForwardMsgQueue.on_before_enqueue_msg(None)



if __name__ == "__main__":
    unittest.main()
