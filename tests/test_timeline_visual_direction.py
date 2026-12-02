import unittest
from unittest.mock import patch

from tools import timeline


DIRECTION = {
    "name": "Editorial Motion",
    "summary": "Restrained editorial visuals",
    "palette": {"accent": "#123456"},
    "typography": {"character": "Condensed sans"},
}


class TimelineVisualDirectionTests(unittest.TestCase):
    def test_pack_loader_preserves_normalized_direction(self):
        result = timeline._pack_as_learned(
            {"id": "test-pack", "visual_direction": DIRECTION},
            {"style_tokens": {"accent": "#ABCDEF"}},
        )
        self.assertEqual(
            result["visual_direction"]["palette"]["accent"], "#123456"
        )
        self.assertEqual(result["style_tokens"]["accent"], "#ABCDEF")

    def test_style_from_attaches_learned_direction(self):
        learned = {
            "style_tokens": {"accent": "#ABCDEF"},
            "visual_direction": DIRECTION,
        }
        with patch.object(timeline, "find_learned", return_value=("test", learned)):
            result = timeline.style_from({"style_preset": "test"})
        self.assertEqual(
            result["visual_direction"]["name"], "Editorial Motion"
        )
        self.assertEqual(result["accent"], "#ABCDEF")

    def test_builtin_recipe_preserves_active_direction(self):
        t = {"style": {
            "apply_recipe": "documentary",
            "accent": "#ABCDEF",
            "visual_direction": DIRECTION,
        }}
        timeline.expand_recipe(t)
        self.assertEqual(
            t["style"]["visual_direction"]["name"], "Editorial Motion"
        )
        self.assertEqual(t["style"]["accent"], "#ABCDEF")

    def test_learned_recipe_uses_its_own_direction(self):
        other = {
            "style_tokens": {"accent": "#654321"},
            "visual_direction": {
                "name": "Cinematic",
                "palette": {"accent": "#654321"},
            },
        }
        t = {"style": {
            "apply_recipe": "cinematic-test",
            "visual_direction": DIRECTION,
        }}
        with patch.object(timeline, "find_learned", return_value=("cinematic-test", other)):
            timeline.expand_recipe(t)
        self.assertEqual(
            t["style"]["visual_direction"]["name"], "Cinematic"
        )



    def test_style_from_translates_direction_and_respects_overrides(self):
            learned = {
                "style_tokens": {
                    "accent": "#ABCDEF",
                    "font": "Inter",
                    "caption": {
                        "font": "Poppins",
                        "position": "bottom"
                    }
                },
                "visual_direction": {
                    "name": "Editorial Motion",
                    "palette": {"accent": "#123456"},
                    "typography": {
                        "character": "Condensed sans",
                        "weight": "bold",
                        "case": "uppercase",
                        "placement": "top"
                    },
                    "motion": {
                        "personality": "fluid smooth",
                        "transitions": ["slide up", "page turn"]
                    }
                }
            }

            with patch.object(
                timeline, "find_learned",
                return_value=("test", learned)
            ):
                result = timeline.style_from({
                    "style_preset": "test",
                    "style_tokens": {
                        "accent": "#FEDCBA",
                        "caption": {"weight": 500}
                    }
                })

            self.assertEqual(result["font"], "Inter")
            self.assertEqual(result["accent"], "#FEDCBA")
            self.assertEqual(result["motion"], "drift")
            self.assertEqual(result["caption"]["font"], "Poppins")
            self.assertEqual(result["caption"]["position"], "bottom")
            self.assertEqual(result["caption"]["weight"], 500)
            self.assertEqual(result["caption"]["case"], "upper")
            self.assertIn("slide-up", result["transitions"])
            self.assertIn("page-turn", result["transitions"])

    def _run_opening_duration_case(self, hook):
        style = {
            "name": "test", "blurb": "test",
            "gap_mul": 1.0, "callout_mul": 1.0, "icon_mul": 1.0,
            "hook": hook, "wash": 0.3, "callout": "plain",
        }
        t = {
            "id": "opening-duration-regression",
            "duration": 30,
            "tracks": {
                "visuals": [{
                    "id": "opening-visual",
                    "kind": "video",
                    "start": 0.0,
                    "end": 21.82,
                    "narration": "Two exchanges can price the same asset differently.",
                }]
            },
        }
        with patch("tools.director_styles.pick", return_value=style), \
             patch("tools.curve_pass.apply",
                   side_effect=lambda layers, *a, **kw: (layers, [])):
            result = timeline.director_pass(t)

        layers = result["tracks"]["layers"]
        return result, layers

    def test_opening_hook_overlays_end_early(self):
        result, layers = self._run_opening_duration_case("top")
        by_kind = {layer["kind"]: layer for layer in layers}

        self.assertIn("kinetic", by_kind)
        self.assertIn("color-wash", by_kind)
        self.assertLessEqual(by_kind["kinetic"]["end"], 3.3)
        self.assertLessEqual(by_kind["color-wash"]["end"], 2.8)
        self.assertEqual(result["tracks"]["visuals"][0]["end"], 21.82)

    def test_quiet_opening_wash_ends_early(self):
        result, layers = self._run_opening_duration_case("quiet")
        washes = [layer for layer in layers if layer["kind"] == "color-wash"]

        self.assertEqual(len(washes), 1)
        self.assertLessEqual(washes[0]["end"], 2.8)
        self.assertEqual(result["tracks"]["visuals"][0]["end"], 21.82)


if __name__ == "__main__":
    unittest.main()
