import sqlite3
import tkinter as tk
from tkinter import ttk
from unittest import TestCase
from unittest.mock import patch
import vault
import opportunities as op


class Projects(TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        vault.setup(self.db)
        self.add("RAG issue?")
        self.add("Try embeddings")

    def add(self,body):
        vault.save(self.db,source="Manual",kind="Question",project="Ash",body=body,approved=True)

    def test_approval(self):
        card, = op.discover(self.db)
        with self.assertRaises(ValueError):
            op.propose(self.db,card)
        self.db.execute("DELETE FROM reviewed_memory WHERE id=2")
        self.add("RAG issue!")
        self.assertFalse(op.discover(self.db))
        with self.assertRaises(ValueError):
            op.propose(self.db,card,True)

    def test_results(self):
        card, = op.discover(self.db)
        self.assertTrue(op.propose(self.db,card,True))
        self.assertFalse(op.propose(self.db,card,True))
        self.db.execute("UPDATE opportunities SET state='Testing'")
        row = self.db.execute("SELECT * FROM opportunities").fetchone()
        self.assertNotIn("RAG issue",str(row))
        with self.assertRaises(ValueError):
            op.record(self.db,row,3,10,1)
        self.assertIn("Target missed",op.record(self.db,row,3,9,1))
        with self.assertRaises(ValueError):
            op.record(self.db,row,3,10,0)

    def test_window(self):
        root = tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        win = op.show(root,self.db)
        controls = [c for frame in win.winfo_children() for c in frame.winfo_children()]
        def click(name):
            next(c for c in controls if isinstance(c,ttk.Button) and c["text"]==name).invoke()
        with patch("tkinter.messagebox.askyesno",return_value=True):
            click("Save proposal")
        click("Start testing")
        for field,value in zip([c for c in controls if isinstance(c,ttk.Entry)],["4","8","0"]):
            field.insert(0,value)
        click("Save result")
        metric,state = self.db.execute("SELECT metric,state FROM opportunities").fetchone()
        self.assertIn("Target met",metric)
        self.assertEqual(state,"Reviewed")
