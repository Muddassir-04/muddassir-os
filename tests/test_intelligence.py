from datetime import date
import sqlite3
import tkinter as tk
from tkinter import ttk
import unittest
import intelligence
import vault


class Intelligence(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        vault.setup(self.db)
        self.day = date(2026, 1, 3)

    def add(self, kind, body, **kw):
        vault.save(self.db, source="Manual", body=body, approved=True, day=self.day,
                   project="Cedar", kind=kind, **kw)

    def view(self, tab):
        return "\n".join(intelligence.snapshot(self.db, self.day)[tab])

    def test_week(self):
        self.add("Achievement","Python demo",observed="2025-12-28")
        self.add("Achievement","Earlier demo",observed="2025-12-27")
        self.add("Achievement","No date")
        self.add("Lesson","Learned Python",observed="2026-01-03")
        self.assertIn("Achievements   1 this week   /   1 previous",self.view("Week"))
        self.assertIn("Python demo",self.view("LinkedIn"))
        for text in ("Earlier demo","No date","Learned Python"):
            self.assertNotIn(text,self.view("LinkedIn"))
        self.assertIn("Python · 2",self.view("Skills"))

    def test_priority(self):
        self.add("Task","Later")
        self.add("Blocker","Fix retrieval",due="2026-01-02")
        self.add("Blocker","Old RAG issue",state="Resolved")
        self.assertTrue(self.view("Open work").startswith("Overdue"))
        self.assertNotIn("Recurring",self.view("Experiments"))
        self.add("Question","Which embeddings?")
        self.assertIn("Recurring",self.view("Experiments"))
        self.assertNotIn("Old RAG",self.view("Experiments"))

    def test_private(self):
        self.add("Lesson","Python demo",observed="2026-01-02")
        self.db.execute("UPDATE reviewed_memory SET body='Python password'")
        before = self.db.total_changes
        self.assertNotIn("password",str(intelligence.snapshot(self.db,self.day)))
        self.assertEqual(before,self.db.total_changes)

    def test_window(self):
        root = tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        from unittest.mock import Mock
        root.open_center = Mock()
        root.review_center = Mock()
        self.add("Task","[M123] Test Python")
        win = intelligence.show(root,self.db)
        win.update()
        tabs = next(w for w in win.winfo_children() if isinstance(w,ttk.Notebook))
        self.assertEqual(len(tabs.tabs()),6)

        tabs.select(1)
        win.update()
        box = next(w for w in win.nametowidget(tabs.select()).winfo_children()
                   if isinstance(w,tk.Text))
        self.assertEqual(len(box.tag_ranges("ref")),2)
        x,y,_,_ = box.bbox(box.tag_ranges("ref")[0])
        box.event_generate("<Motion>",x=x+1,y=y+1)
        box.event_generate("<Button-1>",x=x+1,y=y+1)
        root.review_center.seek_record.assert_called_once_with("M1")

    def test_career_focus(self):
        self.add("Blocker","MCP routing")
        self.add("Achievement","Python tests passed")
        self.add("Lesson","RAG practice")
        before = self.db.total_changes
        text = self.view("Career")
        self.assertIn("Suggested next focus\nAI orchestration",text)
        self.assertIn("[M1]",text)
        self.assertIn("Portfolio exercise",text)
        self.assertIn("No matching achievement",text)
        self.assertEqual(before,self.db.total_changes)

    def test_career_scope(self):
        self.add("Blocker","Python issue",state="Resolved")
        self.add("Lesson","RAG",observed="2025-12-04")
        self.add("Task","Try MCP")
        self.assertIn("Optional starting exercise",self.view("Career"))
        self.add("Decision","Use recall",observed="2025-12-05")
        self.assertIn("Suggested next focus\nML evaluation",self.view("Career"))
        self.db.execute("UPDATE reviewed_memory SET body='recall password' WHERE id=4")
        self.assertNotIn("[M4]",self.view("Career"))
