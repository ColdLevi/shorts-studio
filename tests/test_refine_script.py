"""Offline checks for script scoring + multi-round refinement (tools/build_short.py)."""
import json
import os
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TOOLS = os.path.join(ROOT, "tools")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import build_short as B  # noqa: E402


class RefineScriptTests(unittest.TestCase):
    def test_score_rewards_hook_flow_payoff_and_punishes_textbook(self):
        good = [
            {"narration": "Your cache is why your app crashed at 3 AM."},
            {"narration": "But the keys never expire, so stale data wins."},
            {"narration": "The fix is TTL plus eviction, that's why it works."},
        ]
        bad = [
            {"narration": "Let's dive in."},
            {"narration": "It is important to note caching is useful."},
        ]
        self.assertGreater(B._score_script_quality(good), B._score_script_quality(bad))
        self.assertLessEqual(B._score_script_quality(bad), 5.0)
        self.assertEqual(B._score_script_quality([]), 0.0)

    def test_score_is_topic_agnostic(self):
        # A good script about a completely different topic should score as well as the rate-limiter demo
        a = [
            {"narration": "Why do airplane windows have a tiny hole?"},
            {"narration": "Because the cabin pushes outward, so the outer pane takes the load."},
            {"narration": "The hole equalises pressure, that's why the inner pane stays safe."},
        ]
        b = [
            {"narration": "Your token bucket starts full with 100 tokens."},
            {"narration": "But refilling 10 per second means bursts drain it fast."},
            {"narration": "The fix is a sliding window, that's why it holds steady."},
        ]
        self.assertAlmostEqual(B._score_script_quality(a), B._score_script_quality(b), delta=0.6)

    def _spec(self):
        return {
            "title": "T",
            "beats": [
                {"narration": "Your cache crashes at 3 AM after 24 hours.", "image_prompt": "x"},
                {"narration": "The fix is a 60 second TTL.", "image_prompt": "y", "custom": 1},
            ],
        }

    def test_refine_keeps_count_fields_and_numbers(self):
        calls = []

        def fake(system_prompt, user_prompt, api_key):
            calls.append(user_prompt)
            body = json.loads(user_prompt[user_prompt.index("{"):])
            return json.dumps({"beats": [
                {"narration": b["narration"] + " Here's why it matters.", "image_prompt": b["image_prompt"]}
                for b in body["beats"]
            ]})

        env = dict(os.environ, GEMINI_API_KEY="fake")
        with mock.patch.object(B, "_call_gemini", side_effect=fake), mock.patch.dict(os.environ, env):
            out = B.refine_script(self._spec(), max_rounds=2)
        beats = out["beats"]
        self.assertEqual(len(beats), 2)
        self.assertEqual(beats[1]["custom"], 1)
        self.assertIn("3 AM", beats[0]["narration"])
        self.assertIn("24 hours", beats[0]["narration"])
        self.assertIn("60 second", beats[1]["narration"])
        # second round builds on round one's output
        self.assertEqual(len(calls), 2)
        self.assertIn("REVISION", calls[1])

    def test_refine_rejects_changed_numbers(self):
        def fake(system_prompt, user_prompt, api_key):
            return json.dumps({"beats": [
                {"narration": "Your cache crashes at 9 PM after 2 hours.", "image_prompt": "x"},
                {"narration": "The fix is a 5 second TTL.", "image_prompt": "y"},
            ]})

        env = dict(os.environ, GEMINI_API_KEY="fake")
        with mock.patch.object(B, "_call_gemini", side_effect=fake), mock.patch.dict(os.environ, env):
            out = B.refine_script(self._spec(), max_rounds=2)
        self.assertEqual(out["beats"][0]["narration"], "Your cache crashes at 3 AM after 24 hours.")

    def test_fenced_json_reply_and_bad_count(self):
        self.assertEqual(B._parse_llm_json('```json\n{"beats": []}\n```'), {"beats": []})
        self.assertEqual(B._parse_llm_json('sure: {"beats": [{"narration": "hi"}]}'), {"beats": [{"narration": "hi"}]})
        with self.assertRaises(ValueError):
            B._parse_llm_json("no json here")

        def fake(system_prompt, user_prompt, api_key):
            return json.dumps({"beats": [{"narration": "only one"}]})

        env = dict(os.environ, GEMINI_API_KEY="fake")
        with mock.patch.object(B, "_call_gemini", side_effect=fake), mock.patch.dict(os.environ, env):
            out = B.refine_script(self._spec(), max_rounds=1)
        self.assertEqual(len(out["beats"]), 2)
        self.assertEqual(out["beats"][0]["narration"], "Your cache crashes at 3 AM after 24 hours.")

    def test_long_collage_beats_get_swapped(self):
        spec = {"topic": "Airplane windows", "beats": [
            {"narration": "Why do airplane windows have a tiny hole?", "graphic": {"type": "collage", "panels": []}},
            {"narration": "A small hole lets the air through so pressure equalises between the panes.", "graphic": {"type": "collage", "panels": []}},
        ]}
        times = [{"start": 0.0, "end": 4.0}, {"start": 4.0, "end": 16.0}]
        swapped = B.cap_long_collages(spec["beats"], times, spec, max_sec=9)
        self.assertEqual(swapped, 1)
        self.assertEqual(spec["beats"][0]["graphic"]["type"], "collage")  # short collage stays
        self.assertNotEqual(spec["beats"][1]["graphic"]["type"], "collage")

    def test_no_key_is_noop(self):
        env = {k: v for k, v in os.environ.items() if k not in ("GEMINI_API_KEY", "OPENROUTER_API_KEY", "ANTHROPIC_API_KEY")}
        spec = self._spec()
        with mock.patch.dict(os.environ, env, clear=True):
            out = B.refine_script(spec, max_rounds=2)
        self.assertEqual(out["beats"][0]["narration"], spec["beats"][0]["narration"])


if __name__ == "__main__":
    unittest.main()
