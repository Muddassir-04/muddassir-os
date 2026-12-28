import sqlite3
import unittest
from unittest.mock import patch
import tkinter as tk
from tkinter import ttk
import cockpit,desk,vault
import orchestration as engine


class Comparisons(unittest.TestCase):
    def setUp(self):
        self.db=desk.connect(":memory:")
        self.addCleanup(self.db.close)
        engine.setup(self.db)
        engine.create(self.db,"Cedar","Coding","Rules","Tool","All checks pass","Speed")
        self.s=engine.studies(self.db)[0]
        self.a=("Pass",4,0,1)
        self.b=("Pass",2,1,0)

    def test_speed_and_safety(self):
        for i in range(3):
            engine.record(self.db,self.s.id,str(i),self.a,self.b)
        self.assertIn("Tool leads",engine.report(self.db,self.s))
        engine.record(self.db,self.s.id,"critical",self.a,("Critical miss",1,0,0))
        self.assertIn("Hold.",engine.report(self.db,self.s))

    def test_cost(self):
        i=engine.create(self.db,"Cost demo","Workflow","Rules","Tool","No skips","Cost")
        for n in range(3):
            engine.record(self.db,i,str(n),self.a,self.b)
        self.assertIn("Rules leads",engine.report(self.db,engine.studies(self.db)[0]))
        self.assertFalse(engine.cases(self.db,self.s))

    def test_bad_records(self):
        for x in ("nan",0,-1,"inf"):
            with self.assertRaises(ValueError):
                engine.record(self.db,self.s.id,"sample",self.a,("Pass",x,0,1))
        with self.assertRaises(ValueError):
            engine.record(self.db,self.s.id,"confidential data",self.a,self.b)
        self.assertFalse(engine.cases(self.db,self.s))
        engine.record(self.db,self.s.id,"sample",self.a,self.b)
        with self.assertRaises(sqlite3.IntegrityError):
            engine.record(self.db,self.s.id,"SAMPLE",self.a,self.b)
        self.assertIn("Exploratory",engine.report(self.db,self.s))

    def test_demo(self):
        before=self.db.total_changes
        result=engine.demonstration()
        self.assertIn("Ranked search leads",result)
        self.assertIn("USD 0.03",result)
        self.assertEqual(self.db.total_changes,before)

    def test_ui(self):
        def walk(parent):
            for w in parent.winfo_children():
                yield w
                yield from walk(w)
        def invoke(parent,name):
            next(w for w in walk(parent) if isinstance(w,tk.Button) and w.cget("text")==name).invoke()
        with patch.object(cockpit,"hotkey",lambda _:None), patch("socket.socket",side_effect=AssertionError("Network forbidden")):
            app=desk.gui(self.db)
            try:
                errors=[]
                app.report_callback_exception=lambda *e:errors.append(str(e[1]))
                invoke(app,"AI Orchestration")
                window=app.comparisons
                window.update()
                invoke(window,"New")
                fields=[w for w in walk(window) if type(w)==ttk.Entry]
                fields[0].insert(0,"Demo")
                fields[2].insert(0,"Alternative")
                fields[3].insert(0,"Cites a source")
                invoke(window,"Create comparison")
                for w in walk(window):
                    if type(w)==ttk.Entry:
                        w.insert(0,"1")
                    elif type(w)==ttk.Combobox and "Pass" in w.cget("values"):
                        w.set("Pass")
                invoke(window,"Save paired case")
                self.assertEqual(errors,[])
                self.assertEqual(len(engine.cases(self.db,engine.studies(self.db)[0])),1)
                with patch("tkinter.simpledialog.askstring",return_value="Repeat with more examples"):
                    with patch("tkinter.messagebox.askyesno",return_value=False):
                        invoke(window,"Review decision for Memory")
                        self.assertFalse(vault.records(self.db))
                    with patch("tkinter.messagebox.askyesno",return_value=True):
                        invoke(window,"Review decision for Memory")
                self.assertEqual(vault.records(self.db)[0].kind,"Decision")
                self.assertEqual(errors,[])
            finally:
                app.destroy()
