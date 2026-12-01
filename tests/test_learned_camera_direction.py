import unittest

from tools import timeline


BASE = {
    "name": "classic",
    "base": ["drift"],
    "amp_mul": 1.0,
    "whips": 2,
    "pt_mod": 2,
    "orbit_every": 3,
    "truck_every": 4,
    "last": "pull-out",
}


class LearnedCameraDirectionTests(unittest.TestCase):
    def profile(self, personality):
        return timeline._learned_camera_profile(
            BASE,
            {"motion": {"personality": personality}},
        )

    def test_restrained_profile(self):
        result, name = self.profile("restrained editorial")
        self.assertEqual(name, "restrained")
        self.assertEqual(result["base"], ["hold", "push-in"])
        self.assertEqual(result["whips"], 0)
        self.assertEqual(result["last"], "hold")

    def test_fluid_profile(self):
        result, name = self.profile("fluid smooth floating")
        self.assertEqual(name, "fluid")
        self.assertEqual(result["base"], ["drift", "truck"])
        self.assertEqual(result["whips"], 0)

    def test_handheld_profile(self):
        result, name = self.profile("handheld")
        self.assertEqual(name, "handheld")
        self.assertIn("handheld", result["base"])
        self.assertEqual(result["whips"], 0)

    def test_kinetic_profile(self):
        result, name = self.profile("energetic kinetic")
        self.assertEqual(name, "kinetic")
        self.assertEqual(result["base"], ["push-in", "truck", "orbit"])
        self.assertEqual(result["pt_mod"], 1)

    def test_unknown_personality_preserves_profile(self):
        result, name = self.profile("unclassified visual style")
        self.assertEqual(name, "")
        self.assertEqual(result, BASE)

    def test_missing_direction_preserves_profile(self):
        result, name = timeline._learned_camera_profile(BASE, None)
        self.assertEqual(name, "")
        self.assertEqual(result, BASE)


if __name__ == "__main__":
    unittest.main()
