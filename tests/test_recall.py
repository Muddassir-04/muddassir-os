import unittest
from unittest.mock import patch
import desk,recall


class RecallTests(unittest.TestCase):
    def setUp(self):
        self.db=desk.connect(":memory:")
        self.addCleanup(self.db.close)
        desk.capture(self.db,"Plan: improve workflow latency\nDone: evaluated alert triage\nBlocked: fix false positives","2026-12-01")

    @patch("local_ai.http.client.HTTPConnection",side_effect=AssertionError("network forbidden"))
    def test_no_network(self,client):
        result=recall.lookup(self.db,"planned automation")
        self.assertIn("workflow latency",result)
        self.assertNotIn("triage",result)
        client.assert_not_called()

    def test_status(self):
        self.assertIn("BLOCKED",recall.lookup(self.db,"stuck"))
        self.assertIn("false positives",recall.lookup(self.db,"false alarms"))
        self.assertNotIn("PLAN",recall.lookup(self.db,"completed workflow"))

    def test_long_history(self):
        for i in range(80):
            desk.capture(self.db,f"Note: example {i}","2026-12-02")
        self.assertIn("2026-12-01",recall.lookup(self.db,"runtime"))

    def test_filter(self):
        self.db.execute("INSERT INTO notes VALUES(?,?,?)",("2026-12-01","note","confidential example"))
        self.assertNotIn("confidential",recall.lookup(self.db,"example"))
        self.assertIn("restricted",recall.lookup(self.db,"customer"))
        self.assertIn("No supporting",recall.lookup(self.db,"unrelated"))
