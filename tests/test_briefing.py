import unittest
from datetime import date,timedelta
from unittest.mock import patch
import desk,briefing,recall


class DailyTests(unittest.TestCase):
    def setUp(self):
        self.db=desk.connect(":memory:")
        self.addCleanup(self.db.close)
        self.day=date(2026,12,28)

    def add(self,age,line):
        desk.capture(self.db,line,str(self.day-timedelta(days=age)))

    def test_scope(self):
        self.add(7,"Plan: old")
        self.add(-1,"Done: future")
        self.db.execute("INSERT INTO notes VALUES(?,?,?)",(str(self.day),"note","confidential example"))
        self.assertIn("No eligible",briefing.daily(self.db,self.day))

    def test_context(self):
        self.add(30,"Done: workflow obsolete")
        self.add(29,"Learned: workflow retry")
        self.add(6,"Blocked: automation permissions")
        self.add(0,"Done: workflow baseline")
        with patch("socket.socket",side_effect=AssertionError("offline only")):
            before=self.db.total_changes
            body=briefing.daily(self.db,self.day)
            self.assertEqual(before,self.db.total_changes)
        self.assertIn("Is this blocker still active?",body)
        self.assertIn("workflow retry",body)
        self.assertNotIn("obsolete",body)
        self.assertEqual(body.count("workflow baseline"),1)
        self.assertIn("BLOCKED",body)

    def test_plan_filter(self):
        self.add(0,"Plan: workflow timing\nDone: automation timing")
        result=recall.lookup(self.db,"planned automation")
        self.assertIn("workflow timing",result)
        self.assertNotIn("automation timing",result)
        self.assertIn("Is this plan still relevant?",briefing.daily(self.db,self.day))

    def test_ranking(self):
        cases=[("Plan: streamline workflow","planned automation"),
               ("Done: workflow review","completed workflow"),
               ("Learned: retrieval precision","learned RAG"),
               ("Blocked: latency spike","stuck duration"),
               ("Idea: detection of false positives","idea false alarms"),
               ("Done: benchmark vectors","done benchmark")]
        for line,_ in cases:
            self.add(0,line)
        for idx,(_,query) in enumerate(cases,1):
            hits=recall.lookup(self.db,query).split("\n\n")[1:4]
            self.assertTrue(any(s.startswith(f"[{idx}]") for s in hits),query)
            if "completed" in query or "done" in query:
                self.assertFalse(any("PLAN" in s for s in hits))
