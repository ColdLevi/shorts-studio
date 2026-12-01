import unittest

from tools.visual_language import (
    analyze_reference,
    normalize_visual_direction,
    visual_direction_to_style_tokens,
)


class VisualLanguageTests(unittest.TestCase):
    def test_normalize_bounds_and_palette(self):
        result = normalize_visual_direction({
            "name": "  Editorial   Motion ",
            "confidence": 3,
            "palette": {"accent": "#12abEF", "primary": "red"},
            "signature_details": ["  fine grain  ", "", 123],
            "typography": {"character": "Condensed sans"},
        })
        self.assertEqual(result["name"], "Editorial Motion")
        self.assertEqual(result["confidence"], 1.0)
        self.assertEqual(result["palette"], {"accent": "#12ABEF"})
        self.assertEqual(result["signature_details"], ["fine grain"])

    def test_only_safe_accent_is_translated(self):
        direction = normalize_visual_direction({"palette": {"accent": "#abcdef"}})
        tokens = visual_direction_to_style_tokens(direction, {"font": "existing", "accent": "#000000"})
        self.assertEqual(tokens["accent"], "#ABCDEF")
        self.assertEqual(tokens["font"], "existing")
        self.assertNotIn("motion", tokens)

    def test_callback_contract(self):
        def fake_model(prompt):
            self.assertIn("REFERENCE NOTES:", prompt)
            return {"name": "Test look", "summary": "Clean editorial frames",
                    "palette": {"accent": "#123456"}}
        result = analyze_reference("Dark background with restrained gold accents", fake_model)
        self.assertEqual(result["name"], "Test look")
        self.assertEqual(result["style_tokens"]["accent"], "#123456")
        self.assertIn("visual_direction", result)

    def test_empty_reference_rejected(self):
        with self.assertRaises(ValueError):
            analyze_reference("  ", lambda prompt: {})



    def test_translates_typography_motion_and_visual_finish(self):
            direction = normalize_visual_direction({
                "palette": {
                    "accent": "#123456",
                    "background": "#101010",
                    "primary": "#F0F0F0",
                    "secondary": "#ABCDEF"
                },
                "typography": {
                    "character": "Condensed sans",
                    "weight": "bold",
                    "case": "uppercase",
                    "placement": "top"
                },
                "motion": {
                    "personality": "fluid smooth",
                    "transitions": ["hard cut", "slide up", "page turn"]
                },
                "texture": ["film grain"],
                "shapes_and_graphics": ["technical drawing grid"]
            })

            tokens = visual_direction_to_style_tokens(direction)

            self.assertEqual(tokens["font"], "Oswald")
            self.assertEqual(tokens["caption"]["font"], "Oswald")
            self.assertEqual(tokens["caption"]["weight"], 800)
            self.assertEqual(tokens["caption"]["case"], "upper")
            self.assertEqual(tokens["caption"]["position"], "top")
            self.assertEqual(tokens["motion"], "drift")
            self.assertEqual(
                tokens["transitions"],
                ["page-turn", "slide-up", "cut"]
            )
            self.assertEqual(tokens["accent"], "#123456")
            self.assertEqual(
                tokens["palette"],
                ["#101010", "#F0F0F0", "#ABCDEF"]
            )
            self.assertEqual(tokens["backdrop"], "blueprint")
            self.assertEqual(tokens["fx"]["texture"], "film")

    def test_explicit_base_caption_font_is_preserved(self):
        direction = normalize_visual_direction({
            "typography": {"character": "Condensed sans"}
        })
        tokens = visual_direction_to_style_tokens(
            direction,
            {"font": "Inter", "caption": {"font": "Poppins"}}
        )

        self.assertEqual(tokens["font"], "Oswald")
        self.assertEqual(tokens["caption"]["font"], "Poppins")

if __name__ == "__main__":
    unittest.main()
