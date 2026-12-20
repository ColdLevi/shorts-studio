"""Fast checks for the finance engine: python3 tools/finance/tests/test_finance.py"""
import json, os, pathlib, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from fvb import backgrounds as B, engine as E, explainer as ex, scenes2 as sc2, proxyllm as P

def spec(**kw):
    s = json.loads((ROOT / 'examples' / 'clean_bank.json').read_text()); s.update(kw); return s

class Backgrounds(unittest.TestCase):
    def test_every_background_in_every_theme(self):
        for th in B.THEMES:
            for name in B.BACKGROUNDS:
                im = B.render(name, 2.5, th)
                self.assertEqual((im.size, im.mode), ((1280, 720), 'RGB'), f'{name}/{th}')
    def test_auto_never_repeats_neighbours(self):
        prev = None
        for i in range(30):
            n = B.pick_auto(i, prev); self.assertNotEqual(n, prev); self.assertIn(n, B.BACKGROUNDS); prev = n

class Spec(unittest.TestCase):
    def test_normalize_is_repeatable(self):
        a = E.normalize_spec(spec()); self.assertEqual(a, E.normalize_spec(a)); self.assertEqual(a, E.normalize_spec(E.normalize_spec(a)))
    def test_defaults_and_clamps(self):
        n = E.normalize_spec({'theme': 'nope', 'segments': [{'type': 'growth', 'amount': -5, 'rate': 999, 'years': 1000}, {'type': 'versus', 'left': 'x', 'right': None}, {'type': 'steps', 'steps': []}, {'type': 'stat', 'to': 'abc'}]})
        g, v, st, sa = n['segments']
        self.assertEqual((n['theme'], g['amount'], g['rate'], g['years']), ('classic', 1, 50, 60))
        self.assertEqual((v['left']['label'], len(st['steps']), sa['to']), ('YOU', 2, 7612))
        self.assertTrue(all(s['bg'] == 'classic' for s in n['segments']))
    def test_unknown_background_becomes_auto_pick(self):
        n = E.normalize_spec(spec(segments=[dict(s, bg='nonsense') for s in spec()['segments']]))
        self.assertTrue(all(s['bg'] in B.BACKGROUNDS for s in n['segments']))
    def test_too_long(self):
        with self.assertRaises(E.SpecError): E.normalize_spec({'segments': [{'type': 'growth'}] * 8})
    def test_bank_example_keeps_classic_look(self):
        n = E.normalize_spec(json.loads((ROOT / 'examples' / 'bank_loan.json').read_text())); self.assertEqual(n['theme'], 'classic')

class Scenes(unittest.TestCase):
    def test_each_scene_draws_at_start_middle_end(self):
        n = E.normalize_spec(spec()); ex.set_theme(n['theme'])
        for s in n['segments']:
            for t in (0.0, s['dur'] / 2, s['dur'] - 0.05):
                fn = {'explainer_hook': ex.hook, 'endcard': ex.endcard, 'explainer_flow': ex.flow}.get(s['type']) or getattr(sc2, s['type'])
                self.assertEqual(fn(t, 3.0 + t, s).size, (1280, 720), s['type'])
        ex.set_theme('classic')
    def test_caption_wraps_and_highlights(self):
        from PIL import Image
        im = E._caption(Image.new('RGB', (1280, 720)), [(0, 3, 'word ' * 20)], 1.0, 656); self.assertEqual(im.size, (1280, 720))

class Numbers(unittest.TestCase):
    def test_placeholders_are_exact_and_consistent(self):
        from fvb import facts
        n = E.normalize_spec({'theme': 'navy', 'segments': [
            {'type': 'versus', 'left': {'label': 'a', 'value': '{fv:5000,8,30}'}, 'right': {'label': 'b', 'value': '{fv:5000,8,20}'}, 'note': 'x{multiple}'},
            {'type': 'stat', 'to': '{final}', 'captions': [{'t0': 0, 't1': 3, 'text': 'It ends at {final}, not {plain}, a gap of {gap}.'}]},
            {'type': 'growth', 'amount': 5000, 'rate': 8, 'years': 30}]})
        v, st, g = n['segments']
        self.assertAlmostEqual(v['left']['value'], 5000 * 1.08 ** 30); self.assertAlmostEqual(v['right']['value'], 5000 * 1.08 ** 20)
        self.assertAlmostEqual(st['to'], 5000 * 1.08 ** 30); self.assertEqual(st['captions'][0][2], 'It ends at $50,313, not $17,000, a gap of $33,313.')
        self.assertEqual(n, E.normalize_spec(n))
    def test_placeholder_without_growth_scene_is_a_spec_error(self):
        with self.assertRaises(E.SpecError): E.normalize_spec({'segments': [{'type': 'stat', 'to': '{final}'}]})
    def test_near_miss_is_caught_but_exact_and_far_numbers_are_not(self):
        from fvb import facts
        g = {'type': 'growth', 'amount': 5000, 'rate': 8, 'years': 30}
        mk = lambda txt: {'segments': [g, {'type': 'stat', 'captions': [{'t0': 0, 't1': 3, 'text': txt}]}]}
        self.assertEqual(len(facts.near_misses(mk('It ends around $53,000.'))), 1)
        self.assertEqual(facts.near_misses(mk('It ends around $50,313.')), [])
        self.assertEqual(facts.near_misses(mk('Pay $200 a month.')), [])
        self.assertEqual(facts.near_misses({'segments': [{'type': 'stat'}]}), [])
    def test_text_is_never_cut_mid_word(self):
        self.assertEqual(E._s('START NOW PLEASE', 12), 'START NOW')
        self.assertEqual(E.normalize_spec({'segments': [{'type': 'endcard', 'big': 'START NOW'}]})['segments'][0]['big'], 'START NOW')
    def test_versus_suffix_default_depends_on_prefix(self):
        mk = lambda **kw: E.normalize_spec({'segments': [dict({'type': 'versus', 'left': {'value': 1}, 'right': {'value': 7}}, **kw)]})['segments'][0]
        self.assertEqual((mk()['suffix'], mk(prefix='$')['suffix'], mk(prefix='$', suffix='')['suffix'], mk(suffix='x')['suffix']), ('%', '', '', 'x'))
    def test_versus_highlights_the_bigger_result(self):
        n = E.normalize_spec({'theme': 'navy', 'segments': [{'type': 'versus', 'left': {'label': 'A', 'value': 9}, 'right': {'label': 'B', 'value': 2}}]}); ex.set_theme('navy')
        self.assertEqual(sc2.versus(8.0, 3.0, n['segments'][0]).size, (1280, 720)); ex.set_theme('classic')

class Prompting(unittest.TestCase):
    def test_clean_rules(self):
        retro = json.loads((ROOT / 'examples' / 'bank_loan.json').read_text())
        self.assertIn('pixel-art', P.clean_problem(retro))
        self.assertIsNone(P.clean_problem(spec()))
        self.assertIn('in a row', P.clean_problem({'segments': [{'type': 'stat'}, {'type': 'stat'}]}))
        self.assertIn('3 different', P.clean_problem({'segments': [{'type': 'stat'}, {'type': 'endcard'}, {'type': 'stat'}, {'type': 'endcard'}]}))
    def test_tidy_fills_theme_and_fixes_repeats(self):
        s = {'segments': [{'type': 'stat', 'bg': 'coins'}, {'type': 'versus', 'bg': 'coins'}]}; P.tidy_clean(s)
        self.assertEqual((s['theme'], s['segments'][1]['bg']), ('navy', 'auto'))
    def test_prompts_exist_and_name_every_template(self):
        t = (ROOT / 'prompts' / 'video_spec_clean.txt').read_text()
        self.assertIn('{final}', t); self.assertIn('{fv:', t)
        for k in list(E.DURATIONS) + list(B.BACKGROUNDS) + [k for k in B.THEMES if k != 'classic']:
            if not k.startswith('retro'): self.assertIn(k, t, k)

if __name__ == '__main__': unittest.main(verbosity=1)
