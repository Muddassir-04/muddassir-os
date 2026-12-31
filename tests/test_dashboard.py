import unittest
from datetime import date
from unittest.mock import patch
import tkinter as tk
import dashboard, desk, cockpit, chief, memory


def walk(w):
    for c in w.winfo_children():
        yield c
        yield from walk(c)


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.db=desk.connect(":memory:")
        self.addCleanup(self.db.close)
        chief.setup(self.db)

    def test_counts(self):
        desk.capture(self.db,"Learned: synthetic dates\nPlan: practice","2026-12-28")
        desk.capture(self.db,"Learned: excluded","2026-11-28")
        desk.capture(self.db,"Learned: included","2026-11-29")
        memory.store(self.db,"Claude","a",["coding","agents"],"question")
        self.db.execute("UPDATE signals SET seen='2026-12-28'")
        counts,events=dashboard.activity(self.db,date(2026,12,28))
        self.assertEqual((counts[0],counts[-1],sum(counts)),(1,1,2))
        self.assertEqual(sum(events.values()),1)

    def test_layout(self):
        with patch.object(cockpit,"hotkey",lambda _:None):
            root=desk.gui(self.db)
            self.addCleanup(root.destroy)
            for width in (780,1030,1140):
                root.geometry(f"{width}x510+0+0")
                root.update()
                buttons={c.cget("text"):c for c in walk(root) if isinstance(c,tk.Button) and c.winfo_toplevel()==root}
                for name in ("Save notes","Briefing","History","Activity","LinkedIn studio","Experiment lab","Intelligence","AI Orchestration","Find related","Evening"):
                    b=buttons[name]
                    self.assertTrue(b.winfo_ismapped(),(width,name))
                    self.assertGreaterEqual(b.winfo_width(),b.winfo_reqwidth(),(width,name))
                chart=next(c for c in walk(root) if isinstance(c,tk.Canvas))
                self.assertEqual(bool(chart.winfo_ismapped()),width>=1030)
                buttons["Activity"].invoke()
                self.assertIn("0 learning notes",root.activity_summary)
            for name,result in (("Experiment lab","Add hypothesis"),("LinkedIn studio","Create draft")):
                buttons[name].invoke()
                panel=next(c for c in root.winfo_children() if isinstance(c,tk.Toplevel) and "Chief of Staff" in c.title())
                self.assertTrue(any(result in c.get("1.0","end") for c in walk(panel) if isinstance(c,tk.Text)))
                panel.destroy()

    def test_quick_note(self):
        with patch.object(cockpit,"hotkey",lambda _:None):
            root=desk.gui(self.db)
        self.addCleanup(root.destroy)
        root.update()
        entry=next(c for c in walk(root) if isinstance(c,tk.Text) and c.winfo_toplevel()==root and c["state"]=="normal")
        entry.insert("end","Plan: synthetic case\n\nLearned: small example")
        root.update()
        self.assertTrue(any("2 lines" in c["text"] for c in walk(root) if isinstance(c,tk.Label)))
        entry.focus_force()
        root.update()
        entry.event_generate("<Control-Return>")
        root.update()
        self.assertEqual(self.db.execute("SELECT count(*) FROM notes").fetchone()[0],2)
        self.assertEqual(entry.get("1.0","end-1c"),"")
        entry.insert("end","Plan:")
        entry.event_generate("<Control-Return>")
        root.update()
        self.assertEqual(entry.get("1.0","end-1c"),"Plan:")
