from datetime import date
from unittest import TestCase
import chief,desk,memory


class Signals(TestCase):
    def setUp(self):
        self.db=desk.connect(":memory:")
        self.addCleanup(self.db.close)
        chief.setup(self.db)
        self.day=date(2026,12,28)

    def capture(self,provider,event,key,kind="question",when="2026-12-28"):
        added=memory.store(self.db,provider,event,[key],kind)
        self.db.execute("UPDATE signals SET seen=? WHERE provider=? AND event=?",(when,provider,event))
        return added

    def test_same_event_once_per_provider(self):
        self.assertEqual(self.capture("Claude","a","retrieval"),1)
        self.assertEqual(self.capture("Claude","a","retrieval"),0)
        self.capture("Gemini","a","retrieval","blocked")
        score,key,text=chief.priorities(self.db,self.day)[0]
        self.assertEqual(score,3)
        self.assertIn("Claude (1), Gemini (1)",text)
        self.assertIn("Questions: 1   Possible blockers: 1",text)
        self.assertNotIn("Claude",chief.review(self.db,self.day))

    def test_diversity_and_blockers(self):
        for i in range(10):
            self.capture("ChatGPT",str(i),"coding")
        for source in ("Claude","Gemini"):
            self.capture(source,"b","retrieval")
        self.assertEqual(chief.priorities(self.db,self.day)[0][1],"retrieval")
        desk.capture(self.db,"Blocked: SQL join",str(self.day))
        self.assertEqual(chief.priorities(self.db,self.day)[0][1],"data")

    def test_window_and_privacy(self):
        self.capture("Grok","a","coding",when="2026-11-28")
        self.capture("Gemini","b","data",when="2026-12-29")
        self.capture("Claude","c","automation","unknown")
        self.db.execute("INSERT INTO notes VALUES(?,?,?)",(str(self.day),"done","confidential SQL"))
        self.assertEqual(chief.priorities(self.db,self.day),[])
        self.capture("ChatGPT","d","coding",when="2026-11-29")
        self.assertIn("No matching practice",chief.priorities(self.db,self.day)[0][2])
        desk.capture(self.db,"Learned: Python",str(self.day))
        self.assertIn("Review your earlier result",chief.priorities(self.db,self.day)[0][2])
