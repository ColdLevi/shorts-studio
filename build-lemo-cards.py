import json, os, subprocess, sys

def font_ok(name):
    r = subprocess.run(['git', 'grep', '-q', '-F', name, '--', 'remotion', 'tools'], capture_output=True)
    return r.returncode == 0

def pick_font(want, fallback='Poppins'):
    return want if font_ok(want) else fallback

wc = json.load(open('styles/lemo-watercolor.json', encoding='utf-8'))
SRC = ('Adapted from lemomo-ai/lemo-opuscar, styles/%s/STYLE.md, by LemoLab. Condensed and changed for '
       'Shorts Studio. Licence: check the upstream repository before commercial use.')

def card(cid, name, folder, summary, look, finish, tokens, music, vol, hold, trans, director):
    return {
        'id': cid, 'name': name, 'base': cid, 'summary': summary, 'learned_at': 0,
        'triggers': [cid, cid.replace('-', ' ')],
        'source': SRC % folder,
        'image_style': look, 'image_finish': finish,
        'style_tokens': tokens,
        'music': music, 'music_volume': vol, 'max_hold': hold,
        'director_style': 'restrained',
        'layers_off': wc['layers_off'],
        'camera_style': wc['camera_style'],
        'transitions': trans,
        'sounds': wc['sounds'],
        'director': director,
    }

f1 = pick_font('Inter')
dark = card(
    'lemo-dark-documentary', 'Lemo Dark Documentary', 'dark-documentary',
    'A black night world lit only by a sweeping scan: thin cold blue-white echo lines, one warm amber accent, quiet instrument-style facts.',
    'Radar-sweep night documentary frame: near-black scene, only what a light scan has just touched is lit, thin cold blue-white contour lines, range rings and wireframe echoes, a cold rim light on the subject, a faint survey grid',
    'one clear hero subject on black, one small warm amber accent for the target, low key and high contrast, empty dark space across the top fifth, not a photograph, not a cartoon, no text, no logos, no watermark',
    {'font': f1, 'title': {'font': f1}, 'accent': '#F2C48D', 'palette': ['#05080C', '#B3DBFF'],
     'caption': {'preset': 'subtitle', 'font': f1, 'weight': 500, 'case': 'none', 'position': 'bottom',
                 'color': '#EEF2F6', 'background': 'rgba(5,8,12,0.78)', 'highlight': '#F2C48D'},
     'motion': 'kenburns', 'transition': {'type': 'wipe', 'duration': 0.4}, 'transitions': ['wipe', 'cut'],
     'gfx': {'grain': 0.04}, 'grade': 'contrast(1.12) saturate(0.85) brightness(0.92)',
     'backdrop': 'none', 'vignette': False, 'progress_bar': False},
    'ambient-pad', 0.2, 5.0,
    {'sentence': [['wipe', 0.4], ['cut', 0]], 'mid': ['settle', 0.22]},
    {'essence': 'The world is black until a scan passes. A light sweeps across the subject; what it touches lights up, then settles into thin echoes that fade. Facts are quiet instrument readings.',
     'never': 'ambient daylight look, glowing chrome or floating panels, slides or centred title cards, cross-dissolves, page turns, warm colour on more than one element per frame',
     'camera': 'Slow dolly or push over a surveyed world, a low camera near the ground for weight, a pull back and up to show scale, a hard cut only on an impact.',
     'camera_words': 'dolly, push, pull, hold',
     'sound': 'Ambience first: wind and room tone. A clean sonar ping with quiet echoes on each reveal, low strings held long. At least two near-silences.',
     'pace': 'Slow and exact, one reading or one idea per line, reveals on the beat.',
     'moves': ['Scan reveal: black, a light plane sweeps, the subject exists, then settles into echoes',
               'Sky behind the beam: stars appear only where the scan has passed',
               'Scan rewrites time: a second scan replaces night with day and erases the old labels',
               'Motion echo: wireframe after-images left by a moving machine',
               'Radial ping: the subject becomes the source and a ring of light runs out',
               'Instrument readout: a number counting up to its limit on a thin arc',
               'CRT to scan: the picture collapses into a line that becomes the next shot'],
     'structures': ['A survey of one place, area by area', 'One machine tested against its limit', 'A signal followed from source to receiver'],
     'openings': ['Black, then a light plane sweeps and the subject exists', 'A radial ping from the subject as the first light', 'A vertical sweep that reveals an interior'],
     'endings': ['Echoes fade back to black', 'Pull back and up, then one last ping', 'A line collapses into the dark']})

f2 = pick_font('Poppins')
neon = card(
    'lemo-neon-tubes', 'Lemo Neon Tubes', 'neon-tubes',
    'A rainy night street lit only by neon glass: signs strike with a flicker, double in wet asphalt, and figures switch pose on the beat.',
    'Real neon sign photographed on a rainy night street: bent glass tubes with a saturated gas glow, painted dark boards, wet asphalt and puddles doubling the light, brick and tile tinted by the glow',
    'one clear glowing subject drawn as a single bent tube, deep dark desaturated background, one hero hue with one contrasting hue, strong halo and reflections, empty dark space across the top fifth, not a vector glow line, not LED flex, no text, no watermark',
    {'font': f2, 'title': {'font': f2}, 'accent': '#1FF2D9', 'palette': ['#0A1626', '#FF3D9E'],
     'caption': {'preset': 'subtitle', 'font': f2, 'weight': 700, 'case': 'none', 'position': 'bottom',
                 'color': '#FFFFFF', 'background': 'rgba(10,22,38,0.85)', 'highlight': '#FF3D9E'},
     'motion': 'kenburns', 'transition': {'type': 'cut', 'duration': 0}, 'transitions': ['cut', 'slide-up'],
     'gfx': {'grain': 0.05}, 'grade': 'contrast(1.1) saturate(1.25)',
     'backdrop': 'none', 'vignette': False, 'progress_bar': False},
    'tech-pulse', 0.25, 3.5,
    {'sentence': [['cut', 0], ['slide-up', 0.25]], 'mid': ['settle', 0.22]},
    {'essence': 'A rainy night street lit only by neon signs. Figures are single bent tubes that switch pose on the beat and never morph. The wet street answers the music in reflections.',
     'never': 'daylight, vector glow lines on plain black, LED flex look, smooth in-between animation, screen or hologram light, real brand signs or characters',
     'camera': 'Street level, low and slow, signs as the only strong light. A slight handheld drift, a push on a strike, a pull back to the whole street.',
     'camera_words': 'push, pull, track, hold, tilt',
     'sound': 'Rain hiss and mains hum, a buzz and click on every strike, music with a clear grid, silence when a tube dies.',
     'pace': 'Rhythmic: cuts and pose switches on the beat, short holds.',
     'moves': ['Strike: a sign flickers on, goes dark, then comes to full glow',
               'Pose switch: the figure jumps to a new pose on the beat, no tween',
               'Chaser: light runs along a tube or a border',
               'Puddle double: the sign mirrored in wet asphalt',
               'Failure: flicker, a crack, the glow retreats toward the electrodes'],
     'structures': ['One night walk from sign to sign', "A character's story told only through signs", 'A countdown that dies a tube at a time'],
     'openings': ['Darkness, then a sign strikes with a flicker', 'A single tube traces the first pose', 'Rain on asphalt, a glow arriving in the puddle'],
     'endings': ['The last sign dies tube by tube', 'One tube stays lit in the rain', 'Pull back to the whole wet street']})

for c in (dark, neon):
    assert len(c['image_style']) + len(c['image_finish']) < 620
    json.dump(c, open('styles/%s.json' % c['id'], 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('wrote cards:', dark['id'], neon['id'], '| fonts:', f1, f2)

os.environ['STUDIO_CARDS'] = 'on'
sys.path.insert(0, 'tools')
try:
    import lemo_style as LS
except Exception as e:
    sys.exit('cannot import tools/lemo_style.py: %s' % e)
for cid in (dark['id'], neon['id']):
    c = LS.get(cid)
    if not c:
        sys.exit('loader does not accept ' + cid)
    p = LS.image_prompt('a tall iron tower at night', c['image_style'], '9:16 vertical')
    if not p or not p.startswith(c['image_style']):
        sys.exit('image prompt check failed for ' + cid)
print('loader accepts both cards')
if os.path.exists('tools/test_cards.py'):
    r = subprocess.run([sys.executable, 'tools/test_cards.py'])
    if r.returncode != 0:
        sys.exit('tools/test_cards.py failed, not pushing')
print('all checks passed')
