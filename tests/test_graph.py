import sqlite3
import tkinter as tk
from unittest import TestCase
from unittest.mock import Mock, patch
import graph
import vault


class GraphTests(TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        vault.setup(self.db)

    def add(self, project, body, observed="", kind="Lesson", state=None):
        vault.save(self.db, source="Manual", project=project, body=body, kind=kind,
                   observed=observed, state=state, approved=True)

    def test_order_and_terms(self):
        self.add("Ash","Use RAG and Python")
        self.add("Cedar","Compare embeddings","2025-11-01","Decision")
        self.add("ASH","Retrieval with Python","2025-01-01")
        before = self.db.total_changes
        with patch("socket.socket",side_effect=AssertionError):
            result = graph.index(self.db)
        self.assertEqual(list(result),["Retrieval","Python"])
        self.assertEqual([(m.id,t) for m,t in result["Retrieval"]],
                         [(3,"Retrieval"),(2,"embeddings"),(1,"RAG")])
        self.assertEqual(before,self.db.total_changes)

    def test_exclusions(self):
        self.add("Cedar","Python",kind="Task",state="Dropped")
        self.add("Ash","Drag a box")
        self.add("Ash","RAG")
        self.db.execute("UPDATE reviewed_memory SET body='RAG password' WHERE id=3")
        self.assertEqual(graph.index(self.db),{})

    def test_navigation(self):
        self.add("Ash","Try pytest")
        self.add("Birch","Use Python")
        root = tk.Tk()
        self.addCleanup(root.destroy)
        root.withdraw()
        root.open_center = Mock()
        root.review_center = Mock()
        errors = []
        root.report_callback_exception = lambda *args:errors.append(str(args[1]))
        win = graph.show(root,self.db)
        win.update()
        def walk(w):
            for child in w.winfo_children():
                yield child
                yield from walk(child)
        chart = next(w for w in walk(win) if isinstance(w,tk.Canvas))
        box = next(w for w in walk(win) if isinstance(w,tk.Text))
        def click(widget,x,y):
            widget.event_generate("<Motion>",x=x,y=y)
            widget.event_generate("<Button-1>",x=x,y=y)
            widget.event_generate("<ButtonRelease-1>",x=x,y=y)
            root.update()
        self.assertIn("Use Python",box.get("1.0","end"))
        click(chart,110,105)
        self.assertNotIn("Use Python",box.get("1.0","end"))
        x,y,_,_ = box.bbox(box.tag_ranges("link")[0])
        click(box,x+1,y+1)
        root.review_center.seek_record.assert_called_once_with("M1")
        self.db.execute("DELETE FROM reviewed_memory")
        next(w for w in walk(win) if isinstance(w,tk.Button) and w["text"]=="Refresh").invoke()
        self.assertIn("No matching",box.get("1.0","end"))
        self.assertFalse(chart.find_all())
        self.assertEqual(errors,[])
