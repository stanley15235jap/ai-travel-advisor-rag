import io
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from src.db import GeminiConfig
from src.rag_advisor import (
    MISSING_DATA_LABEL,
    SYSTEM_INSTRUCTION,
    build_rag_prompt,
    call_gemini_generate,
    format_api_error_detail,
    generate_travel_advice,
    mask_api_key,
    safe_console_print,
)


class StrictCp950Stream(io.StringIO):
    encoding = "cp950"

    def write(self, s: str) -> int:
        s.encode("cp950")
        return super().write(s)


SAMPLE_ATTRACTIONS = [
    {
        "id": "Attraction_001",
        "name": "內埤海灘",
        "city": "宜蘭縣",
        "town": "蘇澳鎮",
        "description": "情人灣弧形海灘，適合看海聽浪放鬆。",
        "latitude": 24.582,
        "longitude": 121.873,
        "traffic_info": "搭乘國光客運至南方澳站步行 10 分鐘。",
        "parking_info": "設有免費公共停車場。",
        "fee_info": None,
        "service_time": "",
        "tags": "海灘, 看海",
        "website_url": "https://example.com/neipi",
        "similarity": 0.7388,
    }
]


class TestRagAdvisor(unittest.TestCase):
    def test_build_rag_prompt_includes_fields_missing_markers_and_anti_hallucination_rules(self) -> None:
        prompt = build_rag_prompt("想找海景放鬆的地方，不開車怎麼去？", SAMPLE_ATTRACTIONS)

        self.assertIn("內埤海灘", prompt)
        self.assertIn("宜蘭縣 蘇澳鎮", prompt)
        self.assertIn("搭乘國光客運至南方澳站步行 10 分鐘。", prompt)
        self.assertIn(f"門票收費：{MISSING_DATA_LABEL}", prompt)
        self.assertIn(f"開放時間：{MISSING_DATA_LABEL}", prompt)
        self.assertIn("想找海景放鬆的地方，不開車怎麼去？", prompt)

        self.assertIn("不可捏造", SYSTEM_INSTRUCTION)
        self.assertIn("資料未提供", SYSTEM_INSTRUCTION)
        self.assertIn("推薦景點與推薦原因", SYSTEM_INSTRUCTION)
        self.assertIn("交通建議", SYSTEM_INSTRUCTION)
        self.assertIn("門票／預算與注意事項", SYSTEM_INSTRUCTION)
        self.assertIn("一日或半日遊順遊建議", SYSTEM_INSTRUCTION)

    def test_build_rag_prompt_rejects_empty_query(self) -> None:
        with self.assertRaises(ValueError):
            build_rag_prompt("   ", SAMPLE_ATTRACTIONS)

    def test_generate_travel_advice_short_circuits_on_empty_retrieval(self) -> None:
        fake_cfg = GeminiConfig(api_key="fake-key", model_name="gemini-3.5-flash")
        with (
            patch("src.rag_advisor.get_gemini_config", return_value=fake_cfg),
            patch("src.rag_advisor.search_attractions", return_value=[]),
            patch("src.rag_advisor.call_gemini_generate") as mock_llm,
        ):
            result = generate_travel_advice("不存在的主題", top_k=5, city="不存在縣市")

        mock_llm.assert_not_called()
        self.assertEqual(result["attractions"], [])
        self.assertEqual(result["generation_ms"], 0.0)
        self.assertGreaterEqual(result["retrieval_ms"], 0.0)
        self.assertEqual(result["model"], "gemini-3.5-flash")
        self.assertIn("查無相符", result["answer"])

    def test_generate_travel_advice_returns_structured_payload_with_mock_client(self) -> None:
        fake_cfg = GeminiConfig(api_key="fake-key", model_name="gemini-3.5-flash")
        fake_response = MagicMock()
        fake_response.text = (
            "### 推薦景點與推薦原因\n推薦內埤海灘。\n"
            "### 交通建議\n搭國光客運。\n"
            "### 門票／預算與注意事項\n門票資料未提供。\n"
            "### 一日或半日遊順遊建議\n南方澳半日遊。"
        )
        fake_client = MagicMock()
        fake_client.models.generate_content.return_value = fake_response

        with (
            patch("src.rag_advisor.get_gemini_config", return_value=fake_cfg),
            patch("src.rag_advisor.search_attractions", return_value=SAMPLE_ATTRACTIONS),
            patch("src.rag_advisor.genai.Client", return_value=fake_client),
        ):
            result = generate_travel_advice("想找海景放鬆的地方", top_k=5)

        self.assertEqual(
            set(result.keys()),
            {"answer", "attractions", "retrieval_ms", "generation_ms", "model"},
        )
        self.assertIn("推薦景點與推薦原因", result["answer"])
        self.assertEqual(len(result["attractions"]), 1)
        self.assertEqual(result["model"], "gemini-3.5-flash")
        self.assertGreaterEqual(result["retrieval_ms"], 0.0)
        self.assertGreaterEqual(result["generation_ms"], 0.0)

        call_kwargs = fake_client.models.generate_content.call_args.kwargs
        self.assertEqual(call_kwargs["model"], "gemini-3.5-flash")
        self.assertAlmostEqual(call_kwargs["config"].temperature, 0.2)

    def test_call_gemini_generate_logs_full_error_to_stderr_and_reraises(self) -> None:
        fake_cfg = GeminiConfig(api_key="bad-key", model_name="gemini-3.5-flash")
        api_exc = RuntimeError("429 RESOURCE_EXHAUSTED: Quota exceeded for gemini-3.5-flash")
        fake_client = MagicMock()
        fake_client.models.generate_content.side_effect = api_exc

        stderr_buf = io.StringIO()
        with (
            patch("src.rag_advisor.genai.Client", return_value=fake_client),
            patch("sys.stderr", stderr_buf),
        ):
            with self.assertRaises(RuntimeError) as ctx:
                call_gemini_generate("測試 prompt", gemini_cfg=fake_cfg)

        self.assertIn("429 RESOURCE_EXHAUSTED", str(ctx.exception))
        stderr_output = stderr_buf.getvalue()
        self.assertIn("[RuntimeError]", stderr_output)
        self.assertIn("429 RESOURCE_EXHAUSTED: Quota exceeded for gemini-3.5-flash", stderr_output)
        self.assertEqual(
            format_api_error_detail(api_exc),
            "[RuntimeError] 429 RESOURCE_EXHAUSTED: Quota exceeded for gemini-3.5-flash",
        )

    def test_mask_api_key_hides_secret_and_handles_short_or_empty_keys(self) -> None:
        real_key = "MOCK_GEMINI_KEY_1234567890abcd"
        masked = mask_api_key(real_key)
        self.assertNotIn(real_key, masked)
        self.assertIn("MOCK********abcd", masked)
        self.assertIn(str(len(real_key)), masked)
        self.assertEqual(mask_api_key(""), "(未設定)")
        self.assertEqual(mask_api_key("short"), "*****")

    def test_safe_console_print_survives_windows_cp950_unencodable_characters(self) -> None:
        strict_stream = StrictCp950Stream()
        safe_console_print("景點建議 \U0001F30A 內埤海灘", stream=strict_stream)
        output = strict_stream.getvalue()
        self.assertIn("景點建議", output)
        self.assertIn("內埤海灘", output)
        self.assertIn("?", output)

    def test_call_gemini_generate_prints_masked_request_full_prompt_usage_and_response(self) -> None:
        real_key = "MOCK_GEMINI_KEY_1234567890abcd"
        fake_cfg = GeminiConfig(api_key=real_key, model_name="gemini-3.5-flash")
        fake_response = MagicMock()
        fake_response.text = "### 推薦景點與推薦原因\n推薦內埤海灘看海。"
        fake_response.usage_metadata = SimpleNamespace(
            prompt_token_count=812,
            candidates_token_count=356,
            total_token_count=1168,
        )
        fake_client = MagicMock()
        fake_client.models.generate_content.return_value = fake_response

        stdout_buf = io.StringIO()
        with (
            patch("src.rag_advisor.genai.Client", return_value=fake_client),
            patch("sys.stdout", stdout_buf),
        ):
            answer, used_model = call_gemini_generate("測試 prompt：內埤海灘交通", gemini_cfg=fake_cfg)

        self.assertEqual(used_model, "gemini-3.5-flash")
        self.assertIn("推薦內埤海灘看海。", answer)

        output = stdout_buf.getvalue()
        self.assertIn("[Gemini API Request]", output)
        self.assertIn("[Gemini API Response]", output)
        self.assertIn("gemini-3.5-flash", output)
        self.assertIn("temperature", output)
        self.assertIn("0.2", output)
        self.assertIn(SYSTEM_INSTRUCTION.splitlines()[0], output)
        self.assertIn("測試 prompt：內埤海灘交通", output)
        self.assertIn("812", output)
        self.assertIn("356", output)
        self.assertIn("1168", output)
        self.assertIn("推薦內埤海灘看海。", output)
        self.assertNotIn(real_key, output)
        self.assertIn(mask_api_key(real_key), output)
        self.assertLess(output.index("[Gemini API Request]"), output.index("[Gemini API Response]"))


if __name__ == "__main__":
    unittest.main()
