import sqlite3
import tkinter as tk
from tkinter import ttk
from unittest import TestCase
from unittest.mock import Mock
import editorial as ed
import vault


class Editorial(TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute("CREATE TABLE os_drafts(day TEXT PRIMARY KEY,topic TEXT,body TEXT)")
        vault.setup(self.db)
        self.day=str(vault.today())

    def save(self,text,old=None,approved=True):
        ed.save(self.db,self.day,"Retrieval","Story",text,old,approved)

    def test_rotation(self):
        vault.save(self.db,source="Manual",kind="Lesson",body="RAG MarkerZ",project="Ash",approved=True)
        options=ed.suggestions(self.db,vault.today())
        self.assertEqual(next(iter(options)),"Retrieval")
        self.assertNotIn("MarkerZ",str(options))
        self.save("Test the source")
        tomorrow=vault.today()+ed.timedelta(days=1)
        self.assertTrue(ed.suggestions(self.db,tomorrow)["Retrieval"][1])
        self.day=str(tomorrow)
        with self.assertRaises(ValueError):
            self.save("test   the SOURCE")

    def test_privacy_and_conflict(self):
        with self.assertRaises(ValueError):
            self.save("password")
        with self.assertRaises(ValueError):
            self.save("draft",approved=False)
        self.save("First")
        old=("Retrieval / Story","First")
        self.save("Second",old)
        with self.assertRaises(ValueError):
            self.save("Third",old)
        self.assertEqual(self.db.execute("SELECT body FROM os_drafts").fetchone()[0],"Second")

    def test_editor(self):
        root=tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        refresh=Mock()
        w=ed.planner(root,self.db,refresh)
        root.update()
        box=next(c for frame in w.winfo_children() for c in frame.winfo_children() if isinstance(c,tk.Text))
        check=next(c for c in w.winfo_children() if isinstance(c,ttk.Checkbutton))
        for text in ("One"," Two"):
            box.insert("end",text)
            root.update()
            self.assertFalse(check.instate(["selected"]))
            check.invoke()
        next(c for c in w.winfo_children() if isinstance(c,ttk.Button)).invoke()
        refresh.assert_called_once()
        self.assertEqual(self.db.execute("SELECT body FROM os_drafts").fetchone()[0],"One Two")
