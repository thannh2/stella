"""Offline Groq checks with httpx.MockTransport, never real API calls."""
import json
from pathlib import Path
import sys
import unittest
import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools_setup.check_groq import request_reply, run_checks, command_is_valid


class GroqCheckTests(unittest.TestCase):
    def test_default_probe_sends_one_request(self):
        requests = []
        def respond(request):
            requests.append(request)
            return httpx.Response(200, json={"choices": [{"message": {"content": "4"}}]})
        with httpx.Client(transport=httpx.MockTransport(respond)) as client:
            self.assertEqual(run_checks(client, "fake-model", output=lambda text: None), 0)
        self.assertEqual(len(requests), 1)

    def test_suite_passes_prior_reply_to_followup(self):
        sent = []
        answers = iter(["4", "Acknowledged", "Stella, 15", '{"action":"set_system_volume","arguments":{"level":50}}'])
        def respond(request):
            sent.append(json.loads(request.content))
            return httpx.Response(200, json={"choices": [{"message": {"content": next(answers)}}]})
        with httpx.Client(transport=httpx.MockTransport(respond)) as client:
            self.assertEqual(run_checks(client, "fake-model", True, lambda text: None), 0)
        self.assertEqual(len(sent), 4)
        self.assertEqual(sent[2]["messages"][-2], {"role": "assistant", "content": "Acknowledged"})
        self.assertEqual(sent[3]["response_format"], {"type": "json_object"})

    def test_wrong_arithmetic_stops_before_remaining_suite(self):
        sent = []
        def respond(request):
            sent.append(request)
            return httpx.Response(200, json={"choices": [{"message": {"content": "5"}}]})
        with httpx.Client(transport=httpx.MockTransport(respond)) as client:
            self.assertEqual(run_checks(client, "fake-model", True, lambda text: None), 2)
        self.assertEqual(len(sent), 1)

    def test_empty_reply_is_rejected(self):
        transport = httpx.MockTransport(lambda request: httpx.Response(
            200, json={"choices": [{"message": {"content": ""}}]}))
        with httpx.Client(transport=transport) as client:
            with self.assertRaises(ValueError):
                request_reply(client, "fake-model", [])

    def test_http_error_is_not_retried(self):
        sent = []
        def respond(request):
            sent.append(request)
            return httpx.Response(429, json={"error": {"message": "Quota exceeded"}})
        with httpx.Client(transport=httpx.MockTransport(respond)) as client:
            with self.assertRaises(httpx.HTTPStatusError):
                request_reply(client, "fake-model", [])
        self.assertEqual(len(sent), 1)

    def test_json_check_rejects_wrong_action(self):
        self.assertFalse(command_is_valid('{"action":"run_shell","arguments":{"level":50}}'))
        self.assertFalse(command_is_valid("not json"))


if __name__ == "__main__":
    unittest.main()
