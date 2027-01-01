"""Offline checks for collage beats (tools/collage.py + lemo_style hook).  python3 -m unittest tests/test_collage.py"""
import contextlib
import io
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TOOLS = os.path.join(ROOT, "tools")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import collage as CG  # noqa: E402

VALID_KINDS = {"stat", "bars", "spark", "terminal", "list", "quote", "icon"}
VALID_LAYOUTS = {"hero", "mosaic", "strip", "scatter"}


class CollageTests(unittest.TestCase):
    def test_numbers_are_grounded_and_labelled(self):
        narr = ("Fixed windows allow 200 requests, sliding windows allow 100 requests, "
                "and a token bucket allows 150 requests. Each one costs 5 ms of latency.")
        nums = CG.extract_numbers(narr)
        self.assertEqual([n["value"] for n in nums], [200, 100, 150, 5])
        self.assertEqual(nums[0]["label"], "Fixed windows")
        self.assertEqual(nums[0]["suffix"], " req")
        self.assertEqual(nums[3]["suffix"], "ms")

    def test_build_collage_shape(self):
        narr = ("Your Python app leaks memory because the cache never evicts old entries. "
                "It grows by 50 MB every hour, and after 24 hours the process crashes. "
                "Run `python -m tracemalloc` to see it.")
        c = CG.build_collage(narr, "Debugging a memory leak", seed=7)
        self.assertEqual(c["type"], "collage")
        self.assertIn(c["layout"], VALID_LAYOUTS)
        self.assertGreaterEqual(len(c["panels"]), 2)
        self.assertLessEqual(len(c["panels"]), 6)
        for p in c["panels"]:
            self.assertIn(p["kind"], VALID_KINDS)
        kinds = [p["kind"] for p in c["panels"]]
        self.assertIn("stat", kinds)
        self.assertIn("terminal", kinds)
        # stat label comes from the script
        stat = next(p for p in c["panels"] if p["kind"] == "stat")
        self.assertIn("grows", stat["label"].lower())

    def test_terminal_only_with_backticks(self):
        plain = "Caching saves time but stale data costs more than it saves."
        c = CG.build_collage(plain, "Caching myths", seed=1)
        self.assertNotIn("terminal", [p["kind"] for p in c["panels"]])
        quoted = CG.build_collage("Run `git status` to check the tree.", "Git basics", seed=1)
        term = [p for p in quoted["panels"] if p["kind"] == "terminal"]
        self.assertEqual(len(term), 1)
        self.assertEqual(term[0]["lines"][0]["text"], "$ git status")

    def test_layouts_vary_by_seed(self):
        narr = ("Fixed windows allow 200 requests, sliding windows allow 100 requests, "
                "and a token bucket allows 150 requests. Each one costs 5 ms of latency.")
        layouts, kind_sets, panel_counts = set(), set(), set()
        for s in range(60):
            c = CG.build_collage(narr, "Rate limiter comparison", seed=s)
            layouts.add(c["layout"])
            kind_sets.add(tuple(p["kind"] for p in c["panels"]))
            panel_counts.add(len(c["panels"]))
        self.assertGreaterEqual(len(layouts), 2)
        self.assertGreaterEqual(len(kind_sets), 2)
        self.assertGreaterEqual(len(panel_counts), 2)

    def test_strip_only_for_compact_panels(self):
        narr = ("Your Python app leaks memory because the cache never evicts old entries. "
                "It grows by 50 MB every hour, and after 24 hours the process crashes. "
                "Run `python -m tracemalloc` to see it. Caching saves time, but stale data costs more.")
        for s in range(80):
            c = CG.build_collage(narr, "Debugging a memory leak", seed=s)
            kinds = {p["kind"] for p in c["panels"]}
            if c["layout"] == "strip":
                self.assertFalse(kinds & {"list", "quote", "terminal"})

    def test_deterministic_for_same_seed(self):
        narr = "The token bucket holds 100 tokens and refills at 10 tokens per second."
        a = CG.build_collage(narr, "Token bucket", seed=42)
        b = CG.build_collage(narr, "Token bucket", seed=42)
        self.assertEqual(a, b)

    def test_empty_narration_uses_topic(self):
        c = CG.build_collage("", "Why airplanes have tiny window holes", seed=3)
        self.assertGreaterEqual(len(c["panels"]), 2)
        labels = " ".join(json.dumps(p) for p in c["panels"]).lower()
        self.assertIn("airplane", labels)

    def test_maybe_collage_chance(self):
        self.assertIsNone(CG.maybe_collage("100 tokens", "rate limit", chance=0.0))
        c = CG.maybe_collage("100 tokens", "rate limit", chance=1.0, seed=5)
        self.assertIsNotNone(c)
        self.assertEqual(c["type"], "collage")

    def test_video_gate_is_occasional_and_bypassed_by_env(self):
        env = dict(os.environ)
        env.pop("COLLAGE_CHANCE", None)
        old_seed = env.get("COLLAGE_SEED")
        try:
            os.environ.pop("COLLAGE_CHANCE", None)
            os.environ["COLLAGE_SEED"] = "gate-test"
            # with a fixed seed the gate is deterministic and either on or off for the whole video
            self.assertEqual(CG.collage_video_gate(), CG.collage_video_gate())
            os.environ["COLLAGE_CHANCE"] = "1"
            self.assertTrue(CG.collage_video_gate())
            del os.environ["COLLAGE_CHANCE"]
            # across many video seeds, only a share (~45%) are collage videos
            hits = 0
            for n in range(200):
                os.environ["COLLAGE_SEED"] = str(n)
                hits += 1 if CG.collage_video_gate() else 0
            self.assertGreater(hits, 40)
            self.assertLess(hits, 140)
        finally:
            os.environ.pop("COLLAGE_CHANCE", None)
            if old_seed is None:
                os.environ.pop("COLLAGE_SEED", None)
            else:
                os.environ["COLLAGE_SEED"] = old_seed
            for k, v in env.items():
                os.environ[k] = v

    def test_style_prepare_injects_collage_and_valid_graphic(self):
        os.environ["STUDIO_CARDS"] = "on"
        os.environ["COLLAGE_CHANCE"] = "1"
        os.environ["COLLAGE_SEED"] = "1"
        os.environ.pop("STUDIO_STYLE", None)
        with contextlib.redirect_stdout(io.StringIO()):
            import lemo_style as LS
            spec = {
                "topic": "Rate limiting APIs",
                "style": "lemo-code-first",
                "beats": [
                    {"narration": "A token bucket gets 100 tokens and refills 10 tokens per second."},
                    {"narration": "Fixed windows allow 200 requests while sliding windows allow 100 requests."},
                    {"narration": "Your Python app leaks memory; run `python -m tracemalloc` to see it."},
                    {"narration": "Caching saves time, but stale data costs more."},
                    {"narration": "The outer pane holds the load while the inner pane types as backup."},
                ],
            }
            card = LS.prepare(spec)
        self.assertEqual(card["id"], "lemo-code-first")
        graphics = [b.get("graphic") for b in spec["beats"]]
        self.assertTrue(all(g and isinstance(g, dict) for g in graphics))
        self.assertTrue(all(b["kind"] == "graphic" for b in spec["beats"]))
        collages = [g for g in graphics if g.get("type") == "collage"]
        self.assertGreaterEqual(len(collages), 1)
        self.assertLessEqual(len(collages), 2)  # budget keeps collages occasional
        for g in collages:
            self.assertTrue(2 <= len(g["panels"]) <= 6)

    def test_spec_can_request_collages_and_never_adjacent(self):
        os.environ["STUDIO_CARDS"] = "on"
        os.environ.pop("STUDIO_STYLE", None)
        os.environ.pop("COLLAGE_CHANCE", None)
        with contextlib.redirect_stdout(io.StringIO()):
            import lemo_style as LS
            spec = {
                "topic": "Rate limiting APIs",
                "style": "lemo-code-first",
                "collage_chance": 1.0,
                "beats": [
                    {"narration": "A token bucket gets 100 tokens and refills 10 tokens per second."},
                    {"narration": "Fixed windows allow 200 requests while sliding windows allow 100 requests."},
                    {"narration": "Your Python app leaks memory; run `python -m tracemalloc` to see it."},
                    {"narration": "Caching saves time, but stale data costs more."},
                    {"narration": "Stale keys also keep serving 20 old entries after 1 hour."},
                ],
            }
            LS.prepare(spec)
        types = [b["graphic"]["type"] for b in spec["beats"]]
        cols = [i for i, t in enumerate(types) if t == "collage"]
        self.assertEqual(len(cols), 2)  # budget max
        for a, b in zip(cols, cols[1:]):
            self.assertGreaterEqual(b - a, 2)  # never adjacent
            self.assertEqual(cols[0], 0)        # earliest allowed beat is collaged on a 1.0 override

    def test_code_first_never_routes_to_generic_scene_on_ordinary_words(self):
        os.environ["STUDIO_CARDS"] = "on"
        os.environ["COLLAGE_CHANCE"] = "0"
        os.environ.pop("STUDIO_STYLE", None)
        with contextlib.redirect_stdout(io.StringIO()):
            import lemo_style as LS
            spec = {
                "topic": "Airplane windows",
                "style": "lemo-code-first",
                "beats": [
                    {"narration": "The outer pane holds the load while the inner pane is the backup."},
                    {"narration": "Different window types handle pressure in a demo of the cabin."},
                ],
            }
            LS.prepare(spec)
        self.assertTrue(all(b["kind"] == "graphic" for b in spec["beats"]))
        self.assertTrue(all("scene" not in b for b in spec["beats"]))

    def test_style_card_smooth_transitions(self):
        card = json.load(open(os.path.join(ROOT, "styles", "lemo-code-first.json"), encoding="utf-8"))
        sent = [t for t, _ in card["transitions"]["sentence"]]
        self.assertNotIn("cut", sent)
        self.assertTrue({"fade", "focus", "morph"}.issubset(set(sent)))
        self.assertEqual(card["style_tokens"]["transitions"][0], "fade")
        for ty, _ in card["transitions"]["sentence"] + [card["transitions"]["mid"]]:
            self.assertIn(ty, card["sounds"]["on_transition"])


if __name__ == "__main__":
    unittest.main()
