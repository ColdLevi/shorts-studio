"""Test for blood type diets video generation from Markdown spec."""
import sys, os, unittest
sys.path.insert(0, '.')

from tools.build_short import _parse_md_spec


class BloodLanguageMDTests(unittest.TestCase):
    """Tests for blood type diets Markdown spec parsing."""

    def test_md_spec_parsing(self):
        """Test that Markdown spec is parsed correctly."""
        spec = _parse_md_spec('blood_language.md')

        # Verify title
        self.assertEqual(
            spec['title'], 'Why Blood Type Diets Are a Myth',
            f"Title mismatch: {spec['title']}"
        )

        # Verify topic
        self.assertEqual(
            spec['topic'], 'Blood type diets and nutritional science',
            f"Topic mismatch: {spec['topic']}"
        )

        # Verify style
        self.assertEqual(
            spec['style'], 'lemo-code-first', f"Style mismatch: {spec['style']}"
        )

        # Verify music
        self.assertEqual(
            spec['music'], 'ambient-pad', f"Music mismatch: {spec['music']}"
        )

        # Verify beats count and content
        self.assertEqual(len(spec['beats']), 4, 
                        f"Expected 4 beats, got {len(spec['beats'])}")

        # Beat 1: hook about blood type diets
        self.assertIn(
            'blood type', spec['beats'][0]['narration'].lower(),
            f"Beat 1 should mention blood type: {spec['beats'][0]['narration']}"
        )

        # Beat 2: the science secret
        self.assertTrue(
            'evidence' in spec['beats'][1]['narration'].lower() or 'science' in spec['beats'][1]['narration'].lower(),
            f"Beat 2 should mention science/evidence: {spec['beats'][1]['narration']}"
        )

        # Beat 3: ABO system explanation
        self.assertIn(
            'antigen', spec['beats'][2]['narration'].lower(),
            f"Beat 3 should mention antigens: {spec['beats'][2]['narration']}"
        )

        # Beat 4: takeaway/payoff
        self.assertTrue(
            'diet' in spec['beats'][3]['narration'].lower(),
            f"Beat 4 should have takeaway: {spec['beats'][3]['narration']}"
        )

    def test_spec_required_fields(self):
        """Test that parsed spec has all required fields for build_short."""
        spec = _parse_md_spec('blood_language.md')

        # Verify it has all required fields
        required = ['title', 'topic', 'style', 'music', 'beats']
        for field in required:
            with self.subTest(field=field):
                self.assertIn(field, spec, f"Missing required field: {field}")

        # Verify beats structure
        for i, beat in enumerate(spec['beats']):
            with self.subTest(beat=i):
                self.assertIn('narration', beat, 
                            f"Beat {i} missing narration")
                self.assertIsInstance(
                    beat['narration'], str,
                    f"Beat {i} narration should be string"
                )
                self.assertGreater(
                    len(beat['narration'].strip()), 0,
                    f"Beat {i} narration should not be empty"
                )

    def test_markdown_structure_preserved(self):
        """Test that the markdown structure is properly parsed."""
        spec = _parse_md_spec('blood_language.md')

        # Title should come from the # heading
        self.assertIsNotNone(spec['title'])
        self.assertGreater(len(spec['title']), 0)

        # Topic should come from **Topic:**
        self.assertIsNotNone(spec['topic'])
        self.assertGreater(len(spec['topic']), 0)

        # Style should default to lemo-code-first
        self.assertEqual(spec['style'], 'lemo-code-first')

        # Music should default to ambient-pad
        self.assertEqual(spec['music'], 'ambient-pad')

        # Should have 4 beats
        self.assertEqual(len(spec['beats']), 4)

        # Each beat should have narration from the numbered list
        for i, beat in enumerate(spec['beats']):
            with self.subTest(beat=i):
                self.assertGreater(len(beat['narration'].strip()), 0)
                self.assertIsInstance(beat['narration'], str)
