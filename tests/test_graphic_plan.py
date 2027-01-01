"""Offline checks for grounded graphic selection (tools/graphic_plan.py).  python3 -m unittest tests/test_graphic_plan.py"""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TOOLS = os.path.join(ROOT, "tools")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

os.environ["GRAPHIC_SEED"] = "test"
import graphic_plan as GP  # noqa: E402


class GraphicPlanTests(unittest.TestCase):
    def setUp(self):
        GP.reset_history()

    def test_unrelated_narration_is_not_token_bucket(self):
        narr = ("The cabin is pushing outwards all the time, but the outer pane takes the load. "
                "A small hole lets the air through.")
        for seed in range(12):
            GP.reset_history()
            g = GP.pick_graphic(narr, 0, "Airplane windows", seed=seed)
            blob = json.dumps(g, ensure_ascii=False).lower()
            self.assertNotIn("token", blob)
            self.assertNotIn("rate limiter", blob)
            self.assertNotIn("pytest", blob)
            self.assertNotEqual(g["type"], "terminal")

    def test_terminal_only_with_backticks_and_uses_command(self):
        plain = "Your Python app leaks memory and crashes after 24 hours."
        for seed in range(10):
            GP.reset_history()
            g = GP.pick_graphic(plain, 0, "Memory leak", seed=seed)
            self.assertNotEqual(g["type"], "terminal")
        quoted = "Run `python -m tracemalloc` to see the leak."
        seen_terminal = False
        for seed in range(20):
            GP.reset_history()
            g = GP.pick_graphic(quoted, 0, "Memory leak", seed=seed)
            if g["type"] == "terminal":
                seen_terminal = True
                self.assertEqual(g["lines"][0]["text"], "$ python -m tracemalloc")
            else:
                self.assertNotIn("pytest", json.dumps(g).lower())
        self.assertTrue(seen_terminal)

    def test_numbers_drive_data_graphics(self):
        narr = ("Fixed windows allow 200 requests, sliding windows allow 100 requests, "
                "and a token bucket allows 150 requests.")
        kinds = set()
        for seed in range(30):
            GP.reset_history()
            g = GP.pick_graphic(narr, 0, "Rate limiters", seed=seed)
            kinds.add(g["type"])
            if g["type"] == "bars":
                self.assertEqual([i["value"] for i in g["items"]], [200, 100, 150])
                self.assertEqual(g["suffix"], " req")
            if g["type"] == "counter":
                self.assertEqual(g["value"], 200)
                self.assertEqual(g["suffix"], " req")
        self.assertTrue(kinds & {"bars", "counter", "stats", "line", "pie"})

    def test_percent_is_single_number(self):
        narr = "Battery charging hit 80% in only 30 minutes."
        found = False
        for seed in range(30):
            GP.reset_history()
            g = GP.pick_graphic(narr, 0, "Fast charging", seed=seed)
            if g["type"] == "percent":
                found = True
                self.assertEqual(g["value"], 80)
        self.assertTrue(found)

    def test_myth_needs_myth_language(self):
        plain = "The cabin is pushing outwards, but the outer pane takes the load."
        for seed in range(15):
            GP.reset_history()
            g = GP.pick_graphic(plain, 0, "Airplane windows", seed=seed)
            self.assertNotEqual(g["type"], "myth")
        myth = ("Most people think goldfish have a 3-second memory. "
                "Actually they can remember things for months.")
        found = False
        for seed in range(40):
            GP.reset_history()
            g = GP.pick_graphic(myth, 0, "Goldfish myth", seed=seed)
            if g["type"] == "myth":
                found = True
                self.assertIn("goldfish", g["myth"].lower())
                self.assertIn("remember", g["fact"].lower() or g["myth"].lower())
        self.assertTrue(found)

    def test_renders_vary_for_same_narration(self):
        narr = ("A small hole lets the air through so pressure equalises between the panes.")
        types = set()
        for seed in range(40):
            GP.reset_history()
            types.add(GP.pick_graphic(narr, 0, "Airplane windows", seed=seed)["type"])
        self.assertGreaterEqual(len(types), 3)

    def test_diversity_within_video(self):
        narrs = [
            "Fixed windows allow 200 requests, sliding windows allow 100 requests.",
            "A token bucket holds 100 tokens and refills at 10 tokens per second.",
            "Run `python -m tracemalloc` to see where memory grows.",
            "Most people think caching is always faster, but stale data costs more.",
            "It grows by 50 MB every hour and crashes after 24 hours.",
        ]
        gp = GP
        picks = []
        for i, n in enumerate(narrs):
            g = gp.pick_graphic(n, i, "Rate limiters", seed="video-1")
            picks.append(g["type"])
        self.assertEqual(len(picks), len(narrs))
        # not all the same graphic type, and at least 3 distinct types across the video
        self.assertGreaterEqual(len(set(picks)), 3)
        # resetting at beat 0 gives the same sequence for the same seed
        picks2 = [gp.pick_graphic(n, i, "Rate limiters", seed="video-1")["type"] for i, n in enumerate(narrs)]
        self.assertEqual(picks, picks2)


if __name__ == "__main__":
    unittest.main()
