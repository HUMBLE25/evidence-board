import sys
from copy import deepcopy
from pathlib import Path
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from schedule import schedule


def tasks():
    return [
        {"id": "Q", "owner": "lead", "hours": 2},
        {"id": "A", "owner": "one", "deps": ["Q"], "hours": 5},
        {"id": "B", "owner": "two", "deps": ["Q"], "hours": 3},
        {"id": "S", "owner": "lead", "deps": ["A", "B"], "hours": 2},
    ]


class Scheduling(TestCase):
    def test_parallel_and_weekend(self):
        ts = tasks()
        info = schedule(ts, {"start": "2026-01-09", "deadline": "2026-01-11"})
        self.assertEqual(info["total_hours"], 12)
        self.assertEqual(info["duration_hours"], 9)
        self.assertEqual(info["duration_days"], 2)
        self.assertEqual(info["critical_path"], ["Q", "A", "S"])
        self.assertEqual(info["end"], "2026-01-12")
        self.assertTrue(info["overdue"])
        self.assertEqual(ts[1]["start_h"], ts[2]["start_h"])
        self.assertFalse(ts[2]["critical"])

    def test_serial_resource_and_exact_boundary(self):
        ts = tasks()
        ts[2]["owner"] = ts[1]["owner"]
        info = schedule(ts, {"start": "2026-01-10", "hours_per_day": 6,
                             "weekdays": [6, 7], "deadline": "2026-01-11"})
        self.assertEqual(info["duration_hours"], 12)
        self.assertEqual(info["critical_path"], ["Q", "A", "B", "S"])
        self.assertEqual(info["end"], "2026-01-11")
        self.assertFalse(info["overdue"])

    def test_no_date_blocked_and_done(self):
        ts = tasks()
        ts[0]["status"] = "완료"
        ts[1]["status"] = "차단"
        info = schedule(ts, {})
        self.assertEqual(info["remaining_hours"], 10)
        self.assertEqual(info["blocked"], ["A", "S"])
        self.assertEqual(info["end"], "")
        self.assertTrue(info["warnings"])
        for t in ts:
            t["status"] = "완료"
        done = schedule(ts, {"start": "2026-01-01"})
        self.assertEqual(done["duration_days"], 0)
        self.assertEqual(done["critical_path"], [])

    def test_auto_workers_stable_across_progress(self):
        ts = tasks()
        for t in ts:
            t["owner"] = "자동"
        plan = {"workers": ["a", "b"]}
        updated = deepcopy(ts)
        updated[1]["status"] = "완료"
        updated[2]["status"] = "차단"
        updated[0]["status"] = "완료"
        self.assertEqual(schedule(ts, plan)["duration_hours"], 9)
        schedule(updated, plan)
        self.assertEqual([t["owner"] for t in ts], [t["owner"] for t in updated])
        self.assertNotEqual(ts[1]["owner"], ts[2]["owner"])

    def test_fraction_and_missing(self):
        ts = tasks()
        for t in ts:
            t["hours"] = .1
        info = schedule(ts, {"hours_per_day": .3})
        self.assertEqual(info["duration_days"], 1)
        self.assertEqual(info["duration_hours"], .3)
        self.assertTrue(schedule([{"id":"x","owner":"a"}], {})["warnings"])

    def test_bad_inputs(self):
        for plan in [{"start":"bad"}, {"weekdays":[0]}, {"workers":["A", "A"]},
                     {"hours_per_day": float("nan")}, {"hours_per_day":0}]:
            with self.assertRaises(ValueError):
                schedule(tasks(), plan)
        for deps in [["S"],["missing"]]:
            ts = tasks()
            ts[0]["deps"] = deps
            with self.assertRaises(ValueError):
                schedule(ts,{})
