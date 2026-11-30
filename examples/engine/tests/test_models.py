"""Provider plumbing. No test here touches the network: urlopen is replaced."""

import io
import json
import os
import unittest
from unittest import mock

from engine import models
from engine.config import Rules
from engine.models import ModelError, OpenRouterProvider, parse_json


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def reply(content: str) -> FakeResponse:
    return FakeResponse(json.dumps({"choices": [{"message": {"content": content}}]}).encode())


class OpenRouterTests(unittest.TestCase):
    def test_requires_key(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ModelError):
                OpenRouterProvider()

    def test_decide_asks_for_strict_json_from_the_decision_model(self):
        sent = {}

        def fake_urlopen(req, timeout):
            sent["body"] = json.loads(req.data)
            sent["timeout"] = timeout
            return reply('{"probabilities": [{"id": "P1.1", "p": 0.9}]}')

        probe = {"id": "P1.1", "criterion": "B-X-01", "excerpt": "+x", "context": "c", "question": "q",
                 "true_if": "t", "false_if": "f"}
        with mock.patch.dict(os.environ, {"OPENROUTER_API_KEY": "test-placeholder"}), \
                mock.patch.object(models.urllib.request, "urlopen", fake_urlopen):
            scores = OpenRouterProvider().decide([probe], Rules({}))
        self.assertEqual(scores, {"P1.1": 0.9})
        self.assertEqual(sent["body"]["model"], "google/gemini-3-flash-preview")
        self.assertEqual(sent["body"]["response_format"]["type"], "json_schema")
        self.assertTrue(sent["body"]["response_format"]["json_schema"]["strict"])
        self.assertEqual(sent["timeout"], 120.0)

    def test_budget_per_stage(self):
        with mock.patch.dict(os.environ, {"OPENROUTER_API_KEY": "test-placeholder"}), \
                mock.patch.object(models.urllib.request, "urlopen", lambda req, timeout: reply('{"probes": []}')):
            p = OpenRouterProvider()
            for i in range(models.MAX_REQUESTS_PER_STAGE):
                p.investigate(i, "chunk", Rules({}))
            with self.assertRaises(models.BudgetExceeded):
                p.investigate(99, "chunk", Rules({}))

    def test_parse_json(self):
        self.assertEqual(parse_json('```json\n{"a": 1}\n```'), {"a": 1})
        with self.assertRaises(ModelError):
            parse_json("not json")
        with self.assertRaises(ModelError):
            parse_json("[1, 2]")


if __name__ == "__main__":
    unittest.main()
