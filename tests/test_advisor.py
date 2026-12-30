import sqlite3
import tkinter as tk
from tkinter import ttk
from unittest import TestCase
from unittest.mock import patch
import advisor
import orchestration as engine


class Advice(TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        engine.setup(self.db)
        engine.create(self.db,"Cedar","Coding","Oak","Ash","All tests pass","Speed")
        self.s=engine.studies(self.db)[0]

    def trials(self,last="Pass"):
        for i in range(3):
            engine.record(self.db,self.s.id,str(i),("Pass",1,2,2),(last if i==2 else "Pass",2,1,1))

    def test_tradeoffs(self):
        self.trials()
        before=self.db.total_changes
        with patch("socket.socket",side_effect=AssertionError):
            for key,winner in zip(engine.PRIORITIES,["Oak","Ash","Ash"]):
                self.assertIn("new test — "+winner,advisor.advise(self.db,self.s,key,(True,True)))
        self.assertEqual(before,self.db.total_changes)

    def test_hold(self):
        self.assertIn("Insufficient",advisor.advise(self.db,self.s,"Speed",(True,True)))
        self.trials("Critical miss")
        self.assertIn("Investigate",advisor.advise(self.db,self.s,"Cost",(True,False)))

    def test_eligibility(self):
        self.trials("Fail")
        for flags in [(False,False),(False,True)]:
            self.assertIn("Hold.",advisor.advise(self.db,self.s,"Cost",flags))
        self.assertIn("only eligible",advisor.advise(self.db,self.s,"Cost",(True,True)))

    def test_reset(self):
        self.trials()
        engine.create(self.db,"Elm","Writing","A","B","Facts match","Cost")
        root=tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        win=advisor.show(root,self.db,self.s)
        win.update()
        check=next(c for c in win.winfo_children() if isinstance(c,ttk.Checkbutton))
        check.invoke()
        self.assertTrue(check.instate(["selected"]))
        menu=next(c for frame in win.winfo_children() for c in frame.winfo_children() if isinstance(c,ttk.Combobox))
        menu.current(0)
        menu.event_generate("<<ComboboxSelected>>")
        root.update()
        self.assertFalse(check.instate(["selected"]))
