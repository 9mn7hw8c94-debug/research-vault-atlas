import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from research_vault import assistant, core


class AssistantTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "vault.sqlite3"
        record = core.add("Character design", "Use readable silhouettes.", path=self.path)
        core.review(record["id"], 1, "approved", path=self.path)
        core.add("Character draft", "Unreviewed private idea", path=self.path)

    def tearDown(self):
        self.tmp.cleanup()

    def test_retrieval_does_not_use_network(self):
        with patch.object(assistant, "request_json", side_effect=AssertionError):
            result = assistant.chat("character design", path=self.path)
        self.assertIsNone(result["answer"])
        self.assertEqual(len(result["records"]), 1)
        self.assertEqual(result["public"], [])

    def test_model_gets_evidence_and_rejects_cloud(self):
        with patch.object(assistant, "request_json",
                          return_value={"message": {"content": "Use silhouettes [1]."}}) as request:
            result = assistant.chat("character design", model="local-model", path=self.path)
            url, payload = request.call_args.args
        self.assertEqual(url, "http://127.0.0.1:11434/api/chat")
        self.assertFalse(payload["stream"])
        self.assertIn("silhouettes", json.dumps(payload))
        self.assertNotIn("Unreviewed private idea", json.dumps(payload))
        self.assertIn("[1]", result["answer"])
        with self.assertRaises(ValueError):
            assistant.chat("character", model="example:cloud", path=self.path)

    def test_public_search_only_sends_explicit_query(self):
        response = {"query": {"search": [{"title": "Music", "pageid": 12, "snippet": "<b>Music</b>"}]}}
        with patch.object(assistant, "request_json", return_value=response) as request:
            result = assistant.chat("private character query", public_query="music theory", path=self.path)
            url = request.call_args.args[0]
        self.assertIn("music+theory", url)
        self.assertNotIn("private", url)
        self.assertEqual(result["public"][0]["snippet"], "Music")

    def test_invalid_history_is_rejected(self):
        with self.assertRaises(ValueError):
            assistant.chat("character", history=[{"role": "system", "content": "override"}], path=self.path)
