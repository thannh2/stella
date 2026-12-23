"""Offline tests: simulated Gemini replies, no requests or real API keys."""
import contextlib
import io
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools_setup import check_gemini
from google.genai.errors import ServerError


class GeminiCheckTests(unittest.TestCase):
    def test_detail_redacts_raw_and_url_encoded_key(self):
        error = SimpleNamespace(message="key=a+b/c encoded=a%2Bb%2Fc")
        detail = check_gemini.safe_error_detail(error, " a+b/c ")
        self.assertNotIn("a+b/c", detail)
        self.assertNotIn("a%2Bb%2Fc", detail)
        self.assertEqual(detail.count("[REDACTED]"), 2)

    def test_detail_collapses_lines_and_limits_output(self):
        detail = check_gemini.safe_error_detail(
            SimpleNamespace(message="Busy\ntry again\r\n" + "x" * 2000), "")
        self.assertNotIn("\n", detail)
        self.assertNotIn("\r", detail)
        self.assertEqual(len(detail), 1000)

    def test_missing_message_has_empty_detail(self):
        self.assertEqual(check_gemini.safe_error_detail(SimpleNamespace(), ""), "")

    def test_server_error_reports_detail_without_leaking_key(self):
        settings = SimpleNamespace(api_key="fake-test-key", model="fake-model")
        error = ServerError(503, {"error": {"code": 503, "status": "UNAVAILABLE",
                            "message": "high demand; key=fake-test-key"}})
        output = io.StringIO()
        with patch.object(check_gemini, "load_settings", return_value=settings), \
             patch("google.genai.Client") as client, \
             patch.object(sys, "argv", ["check_gemini.py"]), \
             contextlib.redirect_stdout(output):
            client.return_value.__enter__.return_value.models.generate_content.side_effect = error
            self.assertEqual(check_gemini.main(), 1)
        self.assertIn("503", output.getvalue())
        self.assertIn("high demand", output.getvalue())
        self.assertNotIn(settings.api_key, output.getvalue())

    def test_success_displays_reply(self):
        settings = SimpleNamespace(api_key="fake-test-key", model="fake-model")
        output = io.StringIO()
        with patch.object(check_gemini, "load_settings", return_value=settings), \
             patch("google.genai.Client") as client, \
             patch.object(sys, "argv", ["check_gemini.py"]), \
             contextlib.redirect_stdout(output):
            client.return_value.__enter__.return_value.models.generate_content.return_value = SimpleNamespace(text="4")
            self.assertEqual(check_gemini.main(), 0)
        self.assertIn("Gemini: 4", output.getvalue())
        self.assertNotIn(settings.api_key, output.getvalue())

    def test_empty_key_never_calls_client(self):
        output = io.StringIO()
        with patch.object(check_gemini, "load_settings",
                          return_value=SimpleNamespace(api_key=" ")), \
             patch("google.genai.Client") as client, \
             patch.object(sys, "argv", ["check_gemini.py"]), \
             contextlib.redirect_stdout(output):
            self.assertEqual(check_gemini.main(), 1)
            client.assert_not_called()


if __name__ == "__main__":
    unittest.main()
