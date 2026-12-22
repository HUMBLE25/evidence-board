"""Offline protocol tests. Never launch the CLI or consume model quota."""
import unittest
from pathlib import Path
from unittest.mock import Mock

from scripts.threads import Threads, _Worker, _Rejected


class Contract(unittest.TestCase):
    def setUp(self):
        self.events = []
        self.w = _Worker(Path.cwd(), "worker", "id",
                         lambda *args: self.events.append(args))
        self.w.rpc = Mock(return_value={"turn":{"id":"one"}})

    def note(self, method, **params):
        params.setdefault("threadId","id")
        self.w.handle(dict(method=method, params=params))

    def test_parallel_turn_is_steered(self):
        self.w.send_turn("job")
        self.w.send_turn("new evidence")
        self.assertEqual(self.w.rpc.call_args.args, ("turn/steer",))
        self.assertEqual(self.w.rpc.call_args.kwargs["expectedTurnId"], "one")
        for text,phase in [("context","commentary"),("old",None),("final","final_answer")]:
            self.note("item/completed",turnId="one",item={"type":"agentMessage","phase":phase,"text":text})
        self.note("item/completed",turnId="two",item={"type":"agentMessage","text":"ignore"})
        self.note("item/completed",turnId="one",item={"type":"commandExecution","text":"secret"})
        for _ in range(2):
            self.note("turn/completed",turn={"id":"one","status":"completed"})
        self.assertEqual([(k,t) for _,k,t,_ in self.events],
                         [("started","started"), ("progress","context"), ("reply","final"), ("ended","completed")])

    def test_rejected_steer_waits_for_next_turn(self):
        self.w.send_turn("job")
        self.w.rpc.side_effect=[_Rejected("steer"), {"turn":{"id":"two"}}]
        self.w.send_turn("follow up")
        self.assertEqual(self.w.turn,"one")
        self.note("turn/completed",turn={"id":"one","status":"interrupted"})
        self.assertEqual(self.w.turn,"two")
        self.assertEqual(self.w.rpc.call_args.kwargs["input"][0]["text"],"follow up")
        self.assertIn(("worker","ended","interrupted","id"),self.events)
        self.assertNotIn("reply",[e[1] for e in self.events])

    def test_policy_mismatch(self):
        self.w.write = Mock()
        self.w.rpc.return_value={"thread":{"id":"id"},"sandbox":{"type":"dangerFullAccess"},"approvalPolicy":"never"}
        with self.assertRaises(PermissionError):
            self.w.open()
        self.assertFalse(self.events)

    def test_closed_or_invalid(self):
        group = Threads(Path.cwd(), lambda *args: None)
        with self.assertRaises(ValueError):
            group.send("owner"," ")
        group.close()
        with self.assertRaises(RuntimeError):
            group.send("owner","text")
