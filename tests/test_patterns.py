import sqlite3
import unittest
import patterns
import vault


class Shared(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        vault.setup(self.db)
        self.add("Claude", "Compare RAG answers")

    def add(self, source, body, **kwargs):
        vault.save(self.db, source=source, body=body, approved=True,
                   project=kwargs.pop("project","Demo"), kind=kwargs.pop("kind","Idea"), **kwargs)

    def test_scope(self):
        self.add("Manual","Try embeddings")
        self.add("Claude","Check retrieval")
        self.add("Gemini","Try RAG",project="Other")
        self.add("Grok","RAG problem",kind="Task",state="Resolved")
        self.assertEqual(patterns.report(self.db,True),"")

    def test_duplicate(self):
        self.add("ChatGPT","Compare rag answers!")
        self.assertFalse(patterns.patterns(self.db))

    def test_evidence(self):
        self.add("Gemini","Missing embeddings",kind="Blocker",observed="2025-01-01")
        before = self.db.total_changes
        report = patterns.report(self.db,True)
        for label in ("[M1]", "Claude", "Gemini", "2025-01-01", "open blocker [M2]"):
            self.assertIn(label,report)
        self.assertEqual(before,self.db.total_changes)
        self.db.execute("DELETE FROM reviewed_memory WHERE id=2")
        self.assertFalse(patterns.patterns(self.db))

    def test_privacy(self):
        self.add("Grok","Check vector search")
        self.db.execute("UPDATE reviewed_memory SET body='RAG password' WHERE id=1")
        self.assertFalse(patterns.patterns(self.db))
