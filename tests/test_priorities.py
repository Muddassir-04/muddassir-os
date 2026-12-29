from datetime import date, datetime, timedelta
from unittest import TestCase
from unittest.mock import patch
import briefing
import desk
import vault


class Priorities(TestCase):
    def setUp(self):
        self.db = desk.connect(":memory:")
        self.addCleanup(self.db.close)
        vault.setup(self.db)
        self.day = date(2027, 1, 1)

    def add(self, text, kind="Task", age=0, project="Birch", **kw):
        vault.save(self.db, source="Manual", body=text, kind=kind, project=project,
                   day=self.day-timedelta(days=age), approved=True, **kw)

    def test_deadlines(self):
        self.add("Unscheduled", "Blocker")
        self.add("Tomorrow", due="2027-01-02")
        self.add("Today", due="2027-01-01")
        self.add("Earlier", due="2026-12-31")
        self.add("Finished", due="2026-12-30", state="Resolved")
        text = vault.focus(self.db, self.day)
        self.assertLess(text.index("[M4]"), text.index("[M3]"))
        self.assertLess(text.index("[M3]"), text.index("[M2]"))
        self.assertNotIn("[M1]", text)
        self.assertNotIn("[M5]", text)
        self.assertIn("1 more open", text)

    def test_stale(self):
        self.add("Recent", age=6)
        self.add("Older", age=7)
        self.add("Gone", age=8, state="Dropped")
        text = vault.focus(self.db, self.day)
        self.assertIn("1. Review due", text)
        self.assertEqual(text.count("last edited"), 1)
        self.assertNotIn("Gone", text)

    def test_grouping(self):
        self.add("Test Python?", "Question")
        self.add("Test python!", "Question")
        self.add("Python demo", "Question", project="Cedar")
        self.add("Fix Python", "Blocker", state="Resolved")
        self.assertNotIn("Possible project", briefing.practice(self.db,self.day))
        self.add("How to run pytest?", "Question")
        before = self.db.total_changes
        with patch("socket.socket",side_effect=AssertionError):
            for hour in (9,19):
                text = briefing.render(self.db,datetime(2027,1,1,hour,tzinfo=vault.IST))
                self.assertIn("\n\nPossible project",text)
                self.assertIn("[M5]",text)
                self.assertIn("[M2]",text)
        self.assertEqual(before,self.db.total_changes)

    def test_cutoff(self):
        self.add("RAG", "Lesson", age=30)
        self.add("Python", "Lesson", observed="2026-01-01")
        self.assertFalse(briefing.practice(self.db,self.day))
        self.add("Evaluation", "Lesson", age=29)
        self.assertIn("Practice suggestion",briefing.practice(self.db,self.day))
        self.db.execute("UPDATE reviewed_memory SET body='Evaluation password' WHERE id=3")
        self.assertFalse(briefing.practice(self.db,self.day))
