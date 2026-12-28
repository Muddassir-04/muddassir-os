import os
from pathlib import Path
import tempfile
from contextlib import closing
import unittest
from unittest.mock import patch
import desk
import local_ai
import privacy
import rehearse


class PrivacyTests(unittest.TestCase):
    def test_no_model_by_default(self):
        with patch.dict(os.environ,{"MUDDASSIR_OFFLINE_AI":"0"}), patch("local_ai.http.client.HTTPConnection") as client:
            with self.assertRaises(PermissionError):
                local_ai.call("chat")
            client.assert_not_called()

    def test_sensitive_terms(self):
        with closing(desk.connect(":memory:")) as db:
            for value in ("customer","companyonly","internal","apiKey","confidential","mailbox","https://example.invalid"):
                with self.assertRaises(ValueError):
                    desk.capture(db,"Plan: test\n"+value)
            self.assertEqual(db.execute("SELECT count(*) FROM notes").fetchone()[0],0)

    def test_profiles(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ,{"LOCALAPPDATA":tmp,"MUDDASSIR_PROFILE":"lab"}):
                self.assertEqual(privacy.database().parent.name,"lab")
                self.assertFalse(privacy.database().exists())
                with self.assertRaises(ValueError):
                    privacy.local_path(Path(tmp)/"OneDrive - Test"/"example.db")
                with patch.dict(os.environ,{"MUDDASSIR_PROFILE":"../unsafe"}):
                    with self.assertRaises(ValueError):
                        privacy.database()

    def test_copy_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp)
            src=directory/"staged.sqlite3"
            with closing(desk.connect(src)) as db:
                desk.capture(db,"Plan: synthetic trial")
            before=src.read_bytes()
            self.assertEqual(rehearse.rehearse(directory),{"notes":1})
            self.assertEqual(src.read_bytes(),before)
            with self.assertRaises(FileExistsError):
                rehearse.rehearse(directory)
            (directory/"staged.sqlite3-wal").touch()
            with self.assertRaises(ValueError):
                rehearse.rehearse(directory)
