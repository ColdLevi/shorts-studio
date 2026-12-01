import unittest

from tools.visual_direction_adapter import apply_camera_hints, validate_camera_hint


class CameraAdapterTests(unittest.TestCase):
    def test_valid_fields_survive(self):
        self.assertEqual(
            validate_camera_hint({"move": "push-in", "amp": 1.8, "dir": -1, "wobble": 0.25}),
            {"move": "push-in", "amp": 1.0, "dir": -1, "wobble": 0.25},
        )

    def test_invalid_fields_are_removed(self):
        self.assertEqual(
            validate_camera_hint({"move": "teleport", "amp": "fast", "dir": 0, "wobble": -2}),
            {"wobble": 0.0},
        )

    def test_apply_only_changes_cam(self):
        spec = {"beats": [{"text": "A", "cam": {"move": "orbit", "dir": 1, "unknown": True}},
                          {"text": "B", "cam": {"move": "impossible"}}]}
        result = apply_camera_hints(spec)
        self.assertIs(result, spec)
        self.assertEqual(result["beats"][0]["cam"], {"move": "orbit", "dir": 1})
        self.assertNotIn("cam", result["beats"][1])
        self.assertEqual(result["beats"][0]["text"], "A")


if __name__ == "__main__":
    unittest.main()
