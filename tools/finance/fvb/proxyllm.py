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

def make_spec(topic, retries=2):
    """Ask the model for a spec; validate with the renderer's own checks and let it repair errors."""
    system = (ROOT / 'prompts' / 'video_spec.txt').read_text()
    msgs = [{'role': 'system', 'content': system}, {'role': 'user', 'content': f'Topic: {topic[:300]}'}]
    last = None
    for _ in range(retries + 1):
        out = _chat(msgs)
        try:
            spec = extract_json(out); normalize_spec(spec); return spec
        except (ValueError, SpecError) as e:
            last = e
            msgs += [{'role': 'assistant', 'content': out}, {'role': 'user', 'content': f'That spec was invalid: {e}. Return the corrected JSON object only.'}]
    raise RuntimeError(f'could not get a valid spec: {last}')
