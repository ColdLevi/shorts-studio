"""Tests for the unified pipeline system (smart director, style enforcer, prompts)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.pipelines import VideoSpec, PipelineType, PipelineStage, PipelineRegistry, registry
from tools.pipelines.smart_director import DirectorDecision, SmartDirector
from tools.pipelines.style_enforcer import enforce_style, StyleEnforcer
from tools.pipelines.prompts import get_prompt, build_prompt, GRAPHIC_PLAN_EXAMPLES


class TestSmartDirector(unittest.TestCase):
    def setUp(self):
        self.director = SmartDirector()

    def test_data_spec_routes_code_first(self):
        spec = VideoSpec(
            title="Rate Limiter",
            topic="Building a rate limiter in Spring Boot with AtomicInteger",
            style="lemo-code-first",
            music="tech",
            beats=[
                {"narration": "100 requests hit your API at the exact same millisecond", "image_prompt": ""},
                {"narration": "Fixed window counters let users fire 100 requests at minute boundaries", "image_prompt": ""},
            ],
        )
        analysis = self.director.analyze(spec)
        self.assertEqual(analysis.decision, DirectorDecision.CODE_FIRST)
        self.assertGreater(analysis.confidence, 0.5)

    def test_character_spec_routes_animation(self):
        spec = VideoSpec(
            title="Robot Learns Coding",
            topic="A heartwarming story about a robot learning programming",
            style="lemo-code-first",
            music="ambient-pad",
            character_brief="A small cute robot with LED eyes, metallic blue body",
            beats=[
                {"narration": "Once upon a time, a little robot named Bolt dreamed of creating things", "image_prompt": ""},
                {"narration": "He walked into the coding academy, his antenna twitching with excitement", "image_prompt": ""},
            ],
        )
        analysis = self.director.analyze(spec)
        self.assertEqual(analysis.decision, DirectorDecision.ANIMATION_2_5D)

    def test_character_plus_data_routes_hybrid(self):
        spec = VideoSpec(
            title="Professor Explains Cache",
            topic="A professor character explaining CPU cache hierarchy",
            style="lemo-code-first",
            music="tech",
            character_brief="Elderly professor with glasses and tweed jacket",
            duration_target=60,
            beats=[
                {"narration": "Professor drew the L1 L2 L3 cache diagram on the board", "image_prompt": ""},
                {"narration": "L1 is 1 cycle, L2 is 10 cycles, L3 is 100 cycles", "image_prompt": ""},
            ],
        )
        analysis = self.director.analyze(spec)
        self.assertIn(analysis.decision, (
            DirectorDecision.HYBRID_SEQUENTIAL,
            DirectorDecision.HYBRID_ANIMATED_DATA,
        ))
        self.assertIsNotNone(analysis.hybrid_plan)

    def test_execution_plan_has_stages(self):
        spec = VideoSpec(
            title="Test",
            topic="API caching with a character",
            character_brief="A friendly robot",
            beats=[{"narration": "The robot drew 100 requests per second", "image_prompt": ""}],
        )
        analysis = self.director.analyze(spec)
        plan = self.director.create_execution_plan(analysis, spec)
        self.assertGreater(len(plan["stages"]), 0)
        self.assertIn("decision", plan)


class TestStyleEnforcer(unittest.TestCase):
    def test_detects_hardcoded_color(self):
        enforcer = StyleEnforcer("code_first")
        code = '<div style={{color: "#FF0000"}} />'
        violations = enforcer.check(code)
        rules = [v.rule for v in violations]
        self.assertIn("hardcoded-color", rules)

    def test_auto_fix_color_to_token(self):
        code = '<div style={{color: "#FF0000"}} />'
        fixed, _ = enforce_style(code, "code_first")
        self.assertIn("var(--", fixed)
        self.assertNotIn("#FF0000", fixed)

    def test_auto_fix_easing(self):
        code = "transition: all 300ms ease-in;"
        fixed, _ = enforce_style(code, "code_first")
        self.assertIn("easeOutExpo", fixed)
        self.assertNotIn("easeOutExpoExpo", fixed)

    def test_auto_fix_font_family(self):
        code = 'fontFamily: "Arial", color: "var(--text)"'
        fixed, _ = enforce_style(code, "code_first")
        self.assertIn("var(--font-mono)", fixed)

    def test_known_colors_kept_as_tokens(self):
        code = "color: var(--accent); background: var(--bg);"
        fixed, _ = enforce_style(code, "code_first")
        self.assertIn("var(--accent)", fixed)
        self.assertIn("var(--bg)", fixed)


class TestPromptLibrary(unittest.TestCase):
    def test_get_code_first_prompt(self):
        p = get_prompt("code_first", "graphic_plan")
        self.assertIn("system", p)
        self.assertIn("examples", p)
        self.assertGreater(len(p["examples"]), 0)

    def test_get_animation_prompt(self):
        p = get_prompt("animation_2_5d", "story")
        self.assertIn("system", p)
        self.assertIn("examples", p)

    def test_build_prompt_includes_examples(self):
        p = build_prompt("code_first", "graphic_plan", {"narration": "test"})
        self.assertIn("FEW-SHOT EXAMPLES", p)
        self.assertIn("CURRENT TASK", p)

    def test_examples_have_input_output(self):
        for ex in GRAPHIC_PLAN_EXAMPLES:
            self.assertIn("input", ex)
            self.assertIn("output", ex)
            self.assertIn("narration", ex["input"])


class TestRegistry(unittest.TestCase):
    def test_both_pipelines_registered(self):
        types = registry.list_available()
        self.assertIn(PipelineType.CODE_FIRST, types)
        self.assertIn(PipelineType.ANIMATION_2_5D, types)

    def test_find_best_fit(self):
        spec = VideoSpec(
            title="Test",
            topic="code performance",
            style="lemo-code-first",
            beats=[{"narration": "100ms latency with 90% cache miss", "image_prompt": ""}],
        )
        best, score = registry.find_best_fit(spec)
        self.assertEqual(best, PipelineType.CODE_FIRST)
        self.assertGreater(score, 0)


if __name__ == "__main__":
    unittest.main()