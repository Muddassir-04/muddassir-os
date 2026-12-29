import json
import sqlite3
import unittest
from unittest.mock import patch
import inbox
import vault


class QueueTests(unittest.TestCase):
    def test_formats(self):
        text = "I learned Python\nI decided to try RAG\nI will test retrieval\nIdea for a demo"
        fixtures = {
            "ChatGPT": {"mapping":{"a":{"message":{"author":{"role":"user"},"content":{"parts":[text]}}}}},
            "Claude": {"chat_messages":[{"sender":"human","text":text}]},
            "Gemini": {"header":"Gemini","title":"Prompted "+text},
            "Grok": {"responses":[{"response":{"sender":"human","message":text}}]}
        }
        queue = []
        for source, data in fixtures.items():
            raw = json.dumps([data, data, {"role":"assistant","text":"Ignore me"}]).encode()
            with patch.object(inbox,"blobs",return_value=[raw]):
                items, skipped = inbox.preview(None,source)
            self.assertEqual([i.kind for i in items],["Lesson","Decision","Task","Idea"])
            self.assertEqual(skipped,4)
            queue = inbox.merge(queue,items)
            self.assertEqual(inbox.merge(queue,items),queue)
        self.assertEqual(len(queue),16)

    def test_whole_message_filter(self):
        self.assertFalse(inbox.candidates("Claude","","I learned Python\nI will share a password"))
        self.assertFalse(list(inbox.messages({"role":"user","sender":"assistant","text":"test"},"Claude")))

    def test_atomic_limit(self):
        q = [inbox.proposal("Claude","",f"Test {i}") for i in range(200)]
        with self.assertRaises(ValueError):
            inbox.merge(q,[inbox.proposal("Grok","","Test")])
        self.assertEqual(len(q),200)

    def test_local_history(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        self.assertIn("unknown",inbox.health(db,[]))
        db.execute("CREATE TABLE signals(provider,seen)")
        db.execute("INSERT INTO signals VALUES('Gemini','2025-01-01')")
        before = db.total_changes
        report = inbox.health(db,[inbox.proposal("Gemini","","MarkerZ")])
        self.assertIn("2025-01-01",report)
        self.assertIn("1 pending",report)
        self.assertNotIn("MarkerZ",report)
        self.assertEqual(before,db.total_changes)
