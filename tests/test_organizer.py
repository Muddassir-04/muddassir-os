import unittest
from unittest.mock import patch
from contextlib import closing
import desk,organizer

class OfflineTests(unittest.TestCase):
    def test_mixed(self):
        with patch("socket.socket",side_effect=AssertionError("Network blocked")):
            result=organizer.suggest("I built a demo. I learned SQL. Tomorrow I will test it.\nStuck on latency.\nIdea for a dashboard")
        self.assertEqual([s.split(":")[0] for s in result.splitlines()],["done","learned","plan","blocked","idea"])

    def test_uncertain(self):
        for line in ("I didn't finish", "I built nothing yet?", "If I built it", "I finished A and will do B tomorrow"):
            self.assertEqual(organizer.label(line),"note")
        self.assertEqual(organizer.suggest("Plan: test v1.2. Next step."),"Plan: test v1.2. Next step.")
        with self.assertRaises(ValueError):
            organizer.suggest("customer example")

    def test_editor(self):
        import cockpit,tkinter as tk
        def widgets(parent):
            for x in parent.winfo_children():
                yield x
                yield from widgets(x)
        def button(parent,title):
            return next(x for x in widgets(parent) if isinstance(x,tk.Button) and x.cget("text")==title)
        with closing(desk.connect(":memory:")) as db, patch.object(cockpit,"hotkey",lambda _:None):
            app=desk.gui(db)
            try:
                app.withdraw()
                next(x for x in widgets(app) if isinstance(x,tk.Text)).insert("1.0","I learned SQL. Tomorrow I will practice.")
                button(app,"Organize").invoke()
                self.assertEqual(db.execute("select count(*) from notes").fetchone()[0],0)
                button(app,"Save reviewed lines").invoke()
                self.assertEqual(db.execute("select kind from notes order by rowid").fetchall(),[("learned",),("plan",)])
            finally:
                app.destroy()
