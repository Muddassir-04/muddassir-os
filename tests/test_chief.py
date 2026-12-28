"""Synthetic fixtures only. No desktop, listener, model or external connections."""
import datetime as dt
import sqlite3
import unittest
from unittest.mock import Mock
import chief
import desk
import memory
import private_mcp
import workflow


class ChiefTests(unittest.TestCase):
    def setUp(self):
        self.db = desk.connect(":memory:")
        self.addCleanup(self.db.close)
        self.day = dt.date(2026,12,18)
        desk.capture(self.db,"Plan: test MCP\nLearned: RAG\nBlocked: Qwen",str(self.day))
        chief.setup(self.db)

    def test_preservation(self):
        memory.store(self.db,"Claude","a",["review"],"question")
        chief.setup(self.db)
        self.assertEqual(desk.capture(self.db,"Plan: test MCP",str(self.day)),0)
        self.assertEqual(self.db.execute("SELECT count(*) FROM notes").fetchone()[0],3)
        self.assertEqual(memory.store(self.db,"Claude","a",["review"],"question"),0)
        self.assertEqual(self.db.execute("SELECT count(*) FROM signals").fetchone()[0],1)

    def test_report_boundary_and_separation(self):
        desk.capture(self.db,"Done: old","2026-12-11")
        desk.capture(self.db,"Done: future","2026-12-19")
        memory.store(self.db,"Gemini","x",["branding"],"built")
        before = dt.datetime(2026,12,18,12,4,tzinfo=dt.timezone.utc)
        chief.due(self.db,before)
        read = lambda:self.db.execute("SELECT body FROM os_reviews WHERE ending='2026-12-18'").fetchall()
        self.assertFalse(read())
        for _ in range(2):
            chief.due(self.db,before+dt.timedelta(minutes=1))
        self.assertEqual(len(read()),2)
        for body, in read():
            self.assertIn("Planned work",body)
            self.assertNotRegex(body,"Completed work|old|future|branding")

    def test_priority_and_safe_studio(self):
        self.assertEqual(chief.priorities(self.db,self.day)[0][1],"review")
        with self.assertRaises(ValueError):
            desk.capture(self.db,"Done: confidential sample123",str(self.day))
        self.db.execute("INSERT INTO notes VALUES(?,?,?)",(str(self.day),"done","confidential sample123"))
        self.assertNotIn("sample123",chief.draft(self.db,self.day,"review"))
        with self.assertRaises(sqlite3.IntegrityError):
            chief.draft(self.db,self.day,"coding")
        with self.assertRaises(KeyError):
            chief.draft(self.db,self.day,"private text")

    def test_human_gate(self):
        workflow.promote(self.db,str(self.day),"sample","seconds")
        with self.assertRaises(ValueError):
            chief.experiment(self.db,1,0,1,0,10)
        self.assertIn("Stop",chief.experiment(self.db,1,10,2,1,10))
        self.assertEqual(self.db.execute("SELECT state FROM opportunities").fetchone()[0],"Proposed")

    def test_local_routing(self):
        call=Mock(side_effect=[{"embeddings":[[1,0],[1,0]]},RuntimeError(),
                               {"message":{"content":"A plan [1]"}}])
        result=chief.answer([("plan","test MCP"),("x","confidential text")],"compare MCP",call)
        self.assertIn("A plan [1]",result)
        self.assertEqual([c.kwargs["model"] for c in call.call_args_list],
                         ["nomic-embed-text","qwen3:4b","qwen3:1.7b"])
        self.assertNotIn("confidential",str(call.call_args_list))

    def test_retrieval_limits(self):
        call=Mock(side_effect=RuntimeError())
        with self.assertRaises(ValueError):
            chief.answer([],"api key",call)
        call.assert_not_called()
        self.assertIn("Review sources",chief.answer([("note","MCP")],"MCP",call))
        self.assertIn("No supporting",chief.answer([],"MCP",call))

    def test_mcp(self):
        state={}
        def send(method,params=None):
            return private_mcp.handle(self.db,dict(jsonrpc="2.0",id=1,method=method,params=params),state)
        self.assertIn("error",send("tools/list"))
        send("initialize")
        private_mcp.handle(self.db,dict(jsonrpc="2.0",method="notifications/initialized"),state)
        self.assertIn("error",send("tools/call",{"name":"topic_counts","arguments":{"sql":"anything"}}))
        memory.store(self.db,"ChatGPT","hidden",["automation"])
        reply=str(send("tools/call",{"name":"topic_counts"}))
        self.assertIn("automation",reply)
        self.assertNotRegex(reply,"hidden|ChatGPT|test MCP|Qwen")
