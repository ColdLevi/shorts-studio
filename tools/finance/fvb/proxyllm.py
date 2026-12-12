"""Topic -> validated video spec, through the Shorts Studio LLM proxy (OpenAI-style). No extra packages, no separate API key."""
import json, os, re, time, urllib.request, urllib.error
from pathlib import Path
from .engine import normalize_spec, SpecError

ROOT = Path(__file__).resolve().parent.parent

def _chat(messages, max_tokens=2500):
    base, key = os.environ.get('PROXY_URL', '').rstrip('/'), os.environ.get('PROXY_KEY', '')
    if not base or not key: raise RuntimeError('PROXY_URL / PROXY_KEY are not set (GitHub repo secrets)')
    body = json.dumps({'model': os.getenv('FIN_MODEL', 'smart'), 'messages': messages, 'temperature': 0.4, 'max_tokens': max_tokens}).encode()
    last = None
    for attempt in range(3):
        req = urllib.request.Request(base + '/chat/completions', data=body, headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + key})
        try:
            with urllib.request.urlopen(req, timeout=120) as r: data = json.load(r)
            return data['choices'][0]['message']['content']
        except urllib.error.HTTPError as e:
            if e.code in (401, 403): raise RuntimeError(f'the proxy refused the key (HTTP {e.code}): check the PROXY_KEY secret')
            last = f'HTTP {e.code}'
        except Exception as e:   # noqa: BLE001
            last = str(e)[:120]
        time.sleep(4 * (attempt + 1))
    raise RuntimeError(f'proxy call failed: {last}')

def extract_json(s):
    s = re.sub(r'^```(?:json)?\s*|\s*```$', '', s.strip(), flags=re.M)
    a, b = s.find('{'), s.rfind('}')
    if a < 0 or b <= a: raise ValueError('no JSON object found')
    return json.loads(s[a:b + 1])

RETRO_BLOCK = '''

RETRO FINANCE MODE (the viewer asked for the retro pixel-art style). Rules for this video:
- Build it as: explainer_hook, then one or two retro scenes, then optionally explainer_flow, then endcard.
- You MUST include at least one retro scene. Use retro_bank for stories about banks, deposits, loans, savings rates, how banks make money. Use retro_compound for compound interest, starting early, time, investing for the long run. If the topic fits neither exactly, pick the nearest one and choose numbers that illustrate the topic.
- At least half of the total runtime must be retro scenes. Keep the narration consistent with the numbers on screen.
'''

def has_retro(spec):
    return any(str(sg.get('type', '')).startswith('retro') for sg in (spec.get('segments') or []) if isinstance(sg, dict))

def make_spec(topic, retries=2, style=None):
    """Ask the model for a spec; validate with the renderer's own checks and let it repair errors."""
    system = (ROOT / 'prompts' / 'video_spec.txt').read_text() + (RETRO_BLOCK if style == 'retro' else '')
    msgs = [{'role': 'system', 'content': system}, {'role': 'user', 'content': f'Topic: {topic[:300]}'}]
    last = None
    for _ in range(retries + 1):
        out = _chat(msgs)
        try:
            spec = extract_json(out); normalize_spec(spec)
            if style == 'retro' and not has_retro(spec): raise ValueError('retro finance needs at least one retro_bank or retro_compound scene')
            return spec
        except (ValueError, SpecError) as e:
            last = e
            msgs += [{'role': 'assistant', 'content': out}, {'role': 'user', 'content': f'That spec was invalid: {e}. Return the corrected JSON object only.'}]
    raise RuntimeError(f'could not get a valid spec: {last}')
