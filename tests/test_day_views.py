from datetime import datetime,date,timezone,timedelta
from unittest import TestCase
from unittest.mock import patch
import tkinter as tk
import briefing,desk,vault,cockpit


class Views(TestCase):
    def setUp(self):
        self.db=desk.connect(":memory:")
        self.addCleanup(self.db.close)
        vault.setup(self.db)
        self.day=date(2026,12,31)
        self.switch=datetime(2026,12,31,12,5,tzinfo=timezone.utc)

    def test_local_switch(self):
        self.assertIn("Morning plan",briefing.render(self.db,self.switch-timedelta(seconds=1)))
        self.assertIn("Evening review",briefing.render(self.db,self.switch))
        self.assertIn("Morning plan",briefing.render(self.db,self.switch,"Morning"))
        self.assertEqual(briefing.period(self.switch+timedelta(hours=7)),(date(2027,1,1),"Morning"))

    def test_evidence(self):
        desk.capture(self.db,"Plan: build demo\nLearned: SQL",str(self.day))
        desk.capture(self.db,"Done: old example","2026-12-30")
        for body,state,due in [("A","Open","2027-01-01"),("B","Dropped",""),("C","Resolved",""),("D","Open","2026-12-29")]:
            vault.save(self.db,source="Manual",body=body,kind="Task",project="Cedar",
                       approved=True,day=self.day,state=state,due=due)
        before=self.db.total_changes
        with patch("socket.socket",side_effect=AssertionError("Network forbidden")):
            text=briefing.evening(self.db,self.day)
        self.assertEqual(before,self.db.total_changes)
        self.assertNotIn("old example",text)
        self.assertIn("No completed work",text)
        self.assertIn("PLAN   build demo",text)
        self.assertIn("Due tomorrow · 2027-01-01\n[M1]",text)
        self.assertIn("due today or earlier\n[M4]",text)
        self.assertNotIn("[M2]",text.split("Still open")[1])
        self.assertNotIn("[M3]",text.split("Still open")[1])

    def test_buttons(self):
        with patch.object(cockpit,"hotkey",lambda _:None):
            app=desk.gui(self.db)
        try:
            def walk(w):
                for child in w.winfo_children():
                    yield child
                    yield from walk(child)
            app.geometry("780x510")
            app.update()
            for name,heading in [("Morning","Morning plan"),("Evening","Evening review")]:
                button=next(w for w in walk(app) if isinstance(w,tk.Button) and w.cget("text")==name)
                self.assertTrue(button.winfo_ismapped())
                button.invoke()
                self.assertTrue(any(heading in w.get("1.0","end") and w.winfo_ismapped()
                                    for w in walk(app) if isinstance(w,tk.Text)))
        finally:
            app.destroy()
