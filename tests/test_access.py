import sys
import json
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from access import Access, grants
from board import model
from hub import Hub
from try_board import prepare
from threads import _Worker


class Permissions(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project,_=prepare("permissions",Path(tmp.name))
        self.path=self.project.parent/"average.py"
        self.cfg=self.project.parent/"grants.json"
        self.file={"file":"1-average.py"}

    def test_read_only_denies_write(self):
        a=Access("read",[self.path])
        self.assertEqual([s["name"] for s in a.specs()],["board_read"])
        old=a.execute("board_read",self.file)
        with self.assertRaises(PermissionError):
            a.execute("board_write",dict(self.file,content="bad"))
        self.assertEqual(old.encode(),self.path.read_bytes())

    def test_edit_scope_and_races(self):
        a=Access("edit",[self.path])
        with self.assertRaises(KeyError):
            a.execute("board_read",dict(file="../plan.json"))
        with self.assertRaises(PermissionError):
            a.execute("board_write",dict(self.file,content="bad"))
        a.execute("board_read",self.file)
        self.path.write_text("other","utf8")
        with self.assertRaises(PermissionError):
            a.execute("board_write",dict(self.file,content="bad"))
        a.execute("board_read",self.file)
        a.execute("board_write",dict(self.file,content="ok"))
        self.assertEqual(self.path.read_text("utf8"),"ok")

    def test_web_has_no_file_grants(self):
        self.assertEqual(Access("web").specs(),[])
        with self.assertRaises(ValueError):
            Access("web",[self.path])

    def test_plan_change(self):
        self.assertFalse(Hub(self.project,model).snapshot()["tasks"][0]["granted"])
        g=grants(self.cfg,self.project,model(self.project))
        h=Hub(self.project,model,None,g)
        self.assertTrue(h.snapshot()["tasks"][0]["granted"])
        plan=self.project/"plan.json"
        data=json.loads(plan.read_text("utf-8-sig"))
        data["tasks"][0]["input"]="changed"
        plan.write_text(json.dumps(data),"utf8")
        self.assertFalse(h.snapshot()["tasks"][0]["granted"])

    def test_expire(self):
        a=Access("edit",[self.path])
        a.execute("board_read",self.file)
        w=_Worker(self.project,"dev","id",lambda *args:None,a)
        w.turn="t"
        w.answer="done"
        w.handle({"method":"turn/completed","params":{"threadId":"id","turn":{"id":"t","status":"completed"}}})
        self.assertTrue(w.stop.is_set())
        output=[]
        w.write=output.append
        w.handle({"id":1,"method":"item/tool/call","params":{"threadId":"id","turnId":"t","tool":"board_write","arguments":dict(self.file,content="bad")}})
        self.assertFalse(output[-1]["result"]["success"])
