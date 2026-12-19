"""Finance video job: topic (env FIN_TOPIC) -> spec -> 16:9 mp4 in fin-out/. Run from the repo root by the finance-video workflow."""
import json, os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fvb import backends, proxyllm
from fvb.engine import normalize_spec
from fvb import narrate

OUT = pathlib.Path('fin-out'); OUT.mkdir(exist_ok=True)
def log(*a): print(*a, flush=True)

topic, engine = backends.parse_engine(os.environ.get('FIN_TOPIC', '').strip())
if not topic and not os.environ.get('FIN_SPEC'): sys.exit('no topic given')
note = ''
if engine in ('remotion', 'hyperframes'):
    note = f'\n(You asked for {engine}: finance scenes are not wired to it in Studio yet, so this was rendered with the built-in engine.)'
if os.environ.get('FIN_SPEC'): spec = json.loads(os.environ['FIN_SPEC'])
else:
    style = os.environ.get('FIN_STYLE', '').strip().lower() or None
    log('writing the spec with the proxy...' + (f' (style: {style or "clean"})' if style != 'auto' else ' (clean style)')); spec = proxyllm.make_spec(topic, style=style)
spec = normalize_spec(spec)
vnote, stats = '', None
if os.environ.get('FIN_VOICE_OFF') != '1':
    try:
        log('recording the voice-over...')
        spec, stats = narrate.narrate(spec, OUT / 'voice', OUT / 'voice.wav', log)
        log('voice:', stats)
    except Exception as e:   # noqa: BLE001  the video still goes out, just silent
        log('VOICE FAILED:', e); vnote = f'\n(Voice-over failed: {str(e)[:100]}. Sent without sound.)'
(OUT / 'spec.json').write_text(json.dumps(spec, indent=1, default=list))
log('segments:', [s['type'] for s in spec['segments']], 'total', sum(s['dur'] for s in spec['segments']), 's')
last = [-1]
def prog(f):
    p = int(f * 10)
    if p != last[0]: last[0] = p; log(f'render {p * 10}%')
backends.render(spec, str(OUT / 'video.mp4'), 'pil', 24, prog)
if stats: narrate.mux(OUT / 'video.mp4', OUT / 'voice.wav', OUT / 'final.mp4')
else: (OUT / 'video.mp4').replace(OUT / 'final.mp4')
(OUT / 'caption.txt').write_text((spec.get('title') or topic or 'Finance explainer')[:200] + note + vnote)
(OUT / 'summary.json').write_text(json.dumps({'topic': topic, 'engine': 'pil', 'asked_engine': engine, 'voice': stats, 'segments': [s['type'] for s in spec['segments']]}))
log('done', (OUT / 'final.mp4').stat().st_size, 'bytes')
