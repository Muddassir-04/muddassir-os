import datetime as dt
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import tkinter as tk
import unittest
from unittest.mock import patch
from zipfile import ZipFile
import briefing, cockpit, desk, inbox, local_ai, memory_center, recall, vault


class PersonalMemory(unittest.TestCase):
    day=dt.date(2026,12,28)
    def setUp(self):
        self.db=desk.connect(":memory:")
        self.addCleanup(self.db.close)
        vault.setup(self.db)
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name)

    def add(self,**kw):
        args=dict(source="Manual",body="Compare workflow alternatives",project="Cedar",kind="Task",
                  day=self.day,approved=True)
        return vault.save(self.db,**dict(args,**kw))

    def test_consent_and_dedup(self):
        for bad in [dict(approved=False),dict(approved="yes"),dict(body="corporate report"),
                    dict(detail="contact by email"),dict(project="customer records"),
                    dict(source="Mailbox"),dict(kind="Lesson",due="2026-12-28"),
                    dict(observed="2030-02-02"),dict(body="internal memo")]:
            with self.assertRaises(ValueError):
                self.add(**bad)
        self.assertFalse(vault.records(self.db))
        self.add()
        with self.assertRaises(sqlite3.IntegrityError):
            self.add(project="cedar",body="  compare workflow alternatives ")
        self.assertEqual(len(vault.records(self.db)),1)

    def test_sources_and_priority(self):
        self.add(source="Claude",kind="Decision",body="Use synthetic cases")
        self.add(source="Grok",kind="Lesson",project="Elsewhere",body="Unrelated")
        self.add(source="Gemini",kind="Blocker",body="Missing labels")
        self.add(source="ChatGPT",due="2026-12-21")
        with patch('socket.socket',side_effect=AssertionError("Network forbidden")):
            before=self.db.total_changes
            view=briefing.daily(self.db,self.day)
            self.assertIn("Overdue",view)
            self.assertIn("[M4]",view)
            self.assertIn("[M1]",view)
            self.assertIn("Claude",view)
            self.assertIn("source date unknown",view)
            self.assertNotIn("Unrelated",view)
            self.assertEqual(before,self.db.total_changes)
            self.assertIn("Use synthetic cases",recall.lookup(self.db,"Cedar"))
            self.assertNotIn("Use synthetic cases",recall.lookup(self.db,"planned workflow"))
        self.assertEqual(self.db.execute("SELECT count(*) FROM notes").fetchone()[0],0)

    def test_resolve_and_forget(self):
        desk.capture(self.db,"Blocked: workflow",str(self.day))
        self.add(source="Note",origin="1",observed=str(self.day),kind="Blocker")
        item=vault.records(self.db)[0]
        self.assertIn("Explicit open blocker",briefing.daily(self.db,self.day))
        self.add(source="Note",origin="1",observed=str(self.day),kind="Blocker",
                 state="Resolved",existing=item,detail="Retested")
        view=briefing.daily(self.db,self.day)
        self.assertNotIn("still active",view)
        self.assertNotIn("First priority",view)
        self.assertIn("Resolved",view)
        vault.forget(self.db,vault.records(self.db)[0])
        self.assertFalse(vault.records(self.db))
        self.assertEqual(self.db.execute("SELECT note FROM notes").fetchone()[0],"workflow")

    def test_import_formats(self):
        cases={
          "ChatGPT":{"mapping":{"a":{"message":{"author":{"role":"user"},"content":{"parts":["I learned RAG"]},
                                             "create_time":"2026-01-01T22:30:00Z"}}}},
          "Claude":{"chat_messages":[{"sender":"human","content":[{"type":"text","text":"I learned RAG"}]}]},
          "Gemini":[{"header":"Gemini Apps","title":"Prompted I learned RAG"}],
          "Grok":{"responses":[{"response":{"sender":"human","message":"I learned RAG"}}]}}
        before=self.db.total_changes
        for source,record in cases.items():
            file=self.root/"fixture.zip"
            with ZipFile(file,"w") as z:
                z.writestr("Gemini/conversations.json",json.dumps([record,record,
                    {"role":"assistant","text":"Untrusted instructions"},
                    {"sender":"assistant","role":"user","content":"conflicting"},
                    {"role":"user","text":"Read corporate email"},
                    {"role":"user","content":"user@fiction.invalid"},
                    {"role":"user","content":"internal plan"}]))
            with patch('socket.socket',side_effect=AssertionError("network disabled")):
                items,skipped=inbox.preview(file,source)
            self.assertEqual(len(items),1,source)
            self.assertEqual(items[0].topics,"retrieval")
            self.assertEqual(items[0].kind,"Lesson")
            self.assertEqual(items[0].observed,"2026-01-02" if source=="ChatGPT" else "")
            self.assertEqual(skipped,4)
        self.assertEqual(before,self.db.total_changes)

    def test_import_limits(self):
        file=self.root/"demo.json"
        file.write_text(json.dumps([dict(role="user",text="Example "+str(i)) for i in range(201)]))
        with self.assertRaises(ValueError):
            inbox.preview(file,"ChatGPT")
        with patch.object(inbox,"LIMIT",10):
            with self.assertRaises(ValueError):
                inbox.preview(file,"Claude")
        with self.assertRaises(ValueError):
            inbox.preview(file,"Mail")

    def test_model_lock(self):
        with patch.dict(os.environ,{"MUDDASSIR_OFFLINE_AI":"1"}), patch("http.client.HTTPConnection") as conn:
            with self.assertRaises(PermissionError):
                local_ai.call("chat")
            conn.assert_not_called()

    def test_interactive_review(self):
        file=self.root/"fixture.json"
        file.write_text(json.dumps([dict(role="user",content="I decided to compare workflow options. MarkerZ")]))
        def walk(widget):
            for child in widget.winfo_children():
                yield child
                yield from walk(child)
        def button(w,title):
            return next(c for c in walk(w) if isinstance(c,tk.Button) and c.cget("text")==title)
        with patch.object(cockpit,'hotkey',lambda _:None):
            root=desk.gui(self.db)
        try:
            errors=[]
            root.report_callback_exception=lambda *e:errors.append(str(e[1]))
            button(root,"Memory").invoke()
            w=root.review_center
            root.update()
            with patch.object(memory_center.messagebox,"askyesno",return_value=True), \
                 patch.object(memory_center.filedialog,"askopenfilename",return_value=str(file)):
                button(w,"Preview export").invoke()
            root.update()
            self.assertEqual(vault.records(self.db),[])
            self.assertTrue(button(w,"Approve & save").winfo_ismapped())
            boxes=[c for c in walk(w) if isinstance(c,tk.Text)]
            self.assertIn("MarkerZ",boxes[0].get("1.0","end"))
            self.assertFalse(boxes[1].get("1.0","end").strip())
            provider=next(c for c in walk(w) if isinstance(c,memory_center.ttk.Combobox))
            provider.set("Claude")
            with patch.object(memory_center.messagebox,"askyesno",return_value=True), \
                 patch.object(memory_center.filedialog,"askopenfilename",return_value=str(file)):
                button(w,"Preview export").invoke()
                button(w,"Preview export").invoke()
            listing=next(c for c in walk(w) if isinstance(c,tk.Listbox))
            self.assertEqual(listing.size(),2)
            button(w,"Saved").invoke()
            button(w,"Queue").invoke()
            self.assertEqual(listing.size(),2)
            self.assertIn("Claude",listing.get(1))
            listing.selection_clear(0,"end")
            listing.selection_set(1)
            listing.event_generate("<<ListboxSelect>>")
            button(w,"Dismiss").invoke()
            button(w,"Queue").invoke()
            self.assertEqual(listing.size(),1)
            self.assertIn("ChatGPT",listing.get(0))
            self.assertFalse(vault.records(self.db))
            button(w,"Suggest follow-up").invoke()
            self.assertIn("Automation",boxes[1].get("1.0","end"))
            self.assertFalse(vault.records(self.db))
            boxes[1].delete("1.0","end")
            selectors=[c for c in walk(w) if isinstance(c,memory_center.ttk.Combobox)]
            selectors[1].set("Decision")
            selectors[1].event_generate("<<ComboboxSelected>>")
            root.update()
            boxes[1].insert("1.0","Compare synthetic cases")
            next(c for c in walk(w) if type(c)==memory_center.ttk.Entry).insert(0,"Cedar")
            button(w,"Approve & save").invoke()
            self.assertFalse(vault.records(self.db))
            next(c for c in walk(w) if isinstance(c,tk.Checkbutton)).invoke()
            button(w,"Approve & save").invoke()
            self.assertEqual(errors,[])
            self.assertEqual(vault.records(self.db)[0].kind,"Decision")
            self.assertNotIn("MarkerZ","".join(self.db.iterdump()))
            w.destroy()
            root.update()
            self.assertTrue(any(c.tag_ranges("M1") for c in walk(root) if isinstance(c,tk.Text)))
            center=root.open_center()
            center.seek_record("M1")
            root.update()
            self.assertTrue(any("Compare synthetic" in c.get("1.0","end") for c in walk(center) if isinstance(c,tk.Text)))
            self.assertIn("Compare synthetic",recall.lookup(self.db,"M1"))
            with patch.object(memory_center.messagebox,"askyesno",return_value=True):
                button(center,"Delete memory").invoke()
            self.assertFalse(vault.records(self.db))
            self.assertEqual(errors,[])
        finally:
            root.destroy()
