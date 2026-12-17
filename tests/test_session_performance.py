import csv
from pathlib import Path
import tempfile
import unittest
from pocketport.session_performance import analyze_session


class SessionPerformanceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "session.csv"

    def capture(self, rows):
        with self.path.open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["kind", "at_ms", "phase", "cycle", "frame_ms", "heap_free_kb", "effect_ms", "render_scale"])
            w.writerows(rows)
        return self.path

    def frames(self, count=30):
        return [["frame", cycle * 1000 + i, "arena", cycle, 25 + cycle * 15,
                 4096 - cycle * 512, 4 + cycle * 12, 1] for cycle in range(3) for i in range(count)]

    def test_progressive_and_effect(self):
        x = analyze_session(self.capture(self.frames()))["phases"]["arena"]
        self.assertEqual([t["kind"] for t in x["trends"]], ["progressive-frame-time", "declining-free-memory"])
        self.assertIn("effect_ms", x["cycles"][2]["timing_candidates"])
        self.assertEqual(x["cycles"][2]["metrics"]["render_scale"]["median"], 1)

    def test_sparse_and_missing(self):
        rows = self.frames(5)
        for r in rows:
            r[5] = ""
        x = analyze_session(self.capture(rows))["phases"]["arena"]
        self.assertEqual(x["trends"], [])
        self.assertEqual(x["cycles"][2]["timing_candidates"], [])
        self.assertNotIn("heap_free_kb", x["cycles"][0]["metrics"])

    def test_lifecycle_excludes_sleep_and_marks_incomplete(self):
        rows = self.frames()
        rows += [[k, t, "", "", "", "", "", ""] for k,t in [
            ("suspend_request", 3000), ("suspend_ready", 3100),
            ("resume_request", 60000), ("resume_ready", 62000),
            ("suspend_request", 63000)]]
        x = analyze_session(self.capture(rows))
        self.assertEqual([i["duration_ms"] for i in x["lifecycle_intervals"]], [100, 2000])
        self.assertEqual([i["over_budget"] for i in x["lifecycle_intervals"]], [False, True])
        self.assertEqual(len(x["unpaired_events"]), 1)

    def test_rejects_bad_rows(self):
        for index, value in [(0,"unknown"), (1,"nan"), (3,"1.5"), (4,"0"), (7,"-1")]:
            rows = self.frames()
            rows[0][index] = value
            with self.assertRaises(ValueError):
                analyze_session(self.capture(rows))
        rows = self.frames()
        rows[2][1] = 0
        with self.assertRaises(ValueError):
            analyze_session(self.capture(rows))

    def test_no_cross_phase_trend(self):
        rows = self.frames()
        for r in rows:
            r[2] = "scene-" + str(r[3])
        x = analyze_session(self.capture(rows))
        self.assertTrue(all(not p["trends"] for p in x["phases"].values()))
