"""Render-engine switch. Type 'use remotion' / 'use hyperframes' / 'use pil' in a command to pick the renderer.

  pil          built-in Python renderer (all templates, incl. the retro Professor scene)
  remotion     Node project in ./remotion       (sketch templates)
  hyperframes  Node project in ./hyperframes    (sketch templates)

Both Node engines drive headless Chrome, so run them on GitHub Actions / a server, not a phone.
Override either command with FVB_REMOTION_CMD / FVB_HYPERFRAMES_CMD ({spec} {out} {fps} are filled in).
"""
import json, os, re, shlex, shutil, subprocess, tempfile
from .engine import render_spec, normalize_spec

ENGINES = ('pil', 'remotion', 'hyperframes')
NODE_TYPES = {'explainer_hook', 'explainer_flow', 'endcard'}          # templates ported to the Node engines so far
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_ALIAS = {'pil': 'pil', 'python': 'pil', 'default': 'pil', 'remotion': 'remotion', 'hyperframe': 'hyperframes', 'hyperframes': 'hyperframes'}
_NAMES = '|'.join(sorted(_ALIAS, key=len, reverse=True))
# only at the very start or end of the text, so a topic like "how to use python for investing" is left alone
_RX = re.compile(rf'^\s*use\s+({_NAMES})\b\s*[:,-]?\s*|\s*[,;-]?\s*\buse\s+({_NAMES})\s*$|\s*--engine[= ](\w+)', re.I)
_CMDS = {
    'remotion': ('remotion', 'npx remotion render src/index.ts Video {out} --props={spec}'),
    'hyperframes': ('hyperframes', 'node build.mjs {spec} && npx hyperframes render build --output {out} --fps {fps} --quality standard'),
}

class EngineError(RuntimeError): pass

def resolve(name):
    n = (name or os.getenv('FVB_ENGINE') or 'pil').strip().lower()
    if n not in _ALIAS: raise EngineError(f"unknown engine '{n}' (use one of: {', '.join(ENGINES)})")
    return _ALIAS[n]

def parse_engine(text):
    """'use remotion how banks work' -> ('how banks work', 'remotion'). No engine mentioned -> (text, None)."""
    engine = None
    def grab(m):
        nonlocal engine
        engine = resolve(m.group(1) or m.group(2) or m.group(3)); return ' '
    out = _RX.sub(grab, text or '')
    return (' '.join(out.split()) if engine else (text or '').strip()), engine

def _run_node(engine, spec, out_path, fps):
    sub, default = _CMDS[engine]
    custom = os.getenv(f'FVB_{engine.upper()}_CMD')
    cwd = os.path.join(ROOT, sub)
    if not custom:
        if not shutil.which('node') or not shutil.which('npx'):
            raise EngineError(f'{engine} needs Node.js (22+). Run it on GitHub Actions or a server, or use "use pil".')
        if engine == 'remotion' and not os.path.isdir(os.path.join(cwd, 'node_modules')):
            raise EngineError('remotion project not installed: run `npm install` in ./remotion (or use the GitHub Action).')
    with tempfile.TemporaryDirectory(prefix='fvb_spec_') as d:
        sp = os.path.join(d, 'spec.json')
        with open(sp, 'w') as f: json.dump(spec, f)
        cmd = (custom or default).format(spec=shlex.quote(sp), out=shlex.quote(os.path.abspath(out_path)), fps=int(fps))
        try: r = subprocess.run(cmd, shell=True, cwd=cwd if os.path.isdir(cwd) else None, capture_output=True, text=True, timeout=900)
        except subprocess.TimeoutExpired: raise EngineError(f'{engine} render timed out')
    if r.returncode != 0:
        raise EngineError(f'{engine} failed: {(r.stderr or r.stdout).strip()[-400:]}')
    if not os.path.exists(out_path) or os.path.getsize(out_path) < 1000:
        raise EngineError(f'{engine} finished but produced no video')

def render(spec, out_path, engine=None, fps=24, progress=None):
    """Render `spec` with the chosen engine. Same validation (normalize_spec) for all of them."""
    engine = resolve(engine)
    if engine == 'pil': return render_spec(spec, out_path, fps, progress)
    spec = normalize_spec(spec)
    bad = sorted({s['type'] for s in spec['segments']} - NODE_TYPES)
    if bad: raise EngineError(f"{engine} can't render {', '.join(bad)} yet. Use \"use pil\" for this video.")
    if progress: progress(0.05)
    _run_node(engine, spec, out_path, fps)
    if progress: progress(1.0)
    return out_path
