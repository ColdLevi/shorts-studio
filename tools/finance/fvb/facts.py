"""Numbers the AI must not work out itself. It writes placeholders; the engine fills in exact, consistent values.

  {final} {plain} {gap} {amount} {rate} {years} {multiple}   results of the FIRST growth scene in the video
  {fv:5000,8,30}   compound result of $5,000 at 8% for 30 years      {sv:5000,8,30}   the same with plain (simple) interest
In a number field (stat "to", versus "value") a placeholder on its own becomes a number; anywhere else it becomes text such as $50,313.
near_misses() catches a hand-written number that is close to, but not equal to, a computed one so the model can be told to fix it."""
import copy, re

NAMED = re.compile(r'\{(final|plain|gap|amount|rate|years|multiple)\}')
FORMULA = re.compile(r'\{(fv|sv):\s*([\d,]*\.?\d+)\s*,\s*([\d.]+)\s*,\s*(\d+)\s*\}')
ANY = re.compile(r'\{(?:final|plain|gap|amount|rate|years|multiple|fv|sv)\b[^}]*\}')
NUM_KEYS = {'to', 'from', 'value'}

def fv(a, r, y): return a * (1 + r / 100) ** y
def sv(a, r, y): return a * (1 + r / 100 * y)

def money(x):
    a = abs(x)
    s = f'${a / 1e9:.1f}B' if a >= 1e9 else f'${a / 1e6:.1f}M' if a >= 1e6 else f'${a:,.0f}'
    return ('-' if x < 0 else '') + s

def _clamp(v, lo, hi, d):
    try: x = float(v)
    except (TypeError, ValueError): return d
    return max(lo, min(hi, x))

def growth_facts(spec):
    """Facts from the first growth (or retro_compound) scene, computed exactly like the renderer computes them."""
    for sg in (spec.get('segments') or []):
        if isinstance(sg, dict) and sg.get('type') in ('growth', 'retro_compound'):
            a, r, y = _clamp(sg.get('amount'), 1, 1e7, 1000), _clamp(sg.get('rate'), .1, 50, 7), int(_clamp(sg.get('years'), 2, 60, 30))
            f, p = fv(a, r, y), sv(a, r, y)
            return {'amount': a, 'rate': r, 'years': y, 'final': f, 'plain': p, 'gap': f - p, 'multiple': f / a}
    return None

def _formula(m): return (fv if m.group(1) == 'fv' else sv)(_clamp(m.group(2).replace(',', ''), 0, 1e9, 0), _clamp(m.group(3), 0, 100, 0), int(_clamp(m.group(4), 0, 100, 0)))

def _text_value(name, f):
    if name in ('amount', 'final', 'plain', 'gap'): return money(f[name])
    if name == 'rate': return f"{f['rate']:g}%"
    if name == 'years': return str(f['years'])
    return f"{f['multiple']:.1f}x"

def _resolve_str(s, facts, numeric):
    m = NAMED.fullmatch(s.strip()) or FORMULA.fullmatch(s.strip())
    if numeric and m:
        if m.re is FORMULA: return _formula(m)
        if facts is None: raise ValueError(f'{m.group(0)} needs a growth scene in the video (it is computed from that scene)')
        return float(facts[m.group(1)])
    def named(mm):
        if facts is None: raise ValueError(f'{mm.group(0)} needs a growth scene in the video (it is computed from that scene)')
        return _text_value(mm.group(1), facts)
    return FORMULA.sub(lambda mm: money(_formula(mm)), NAMED.sub(named, s))

def resolve(spec):
    """A copy of spec with every placeholder replaced. Raises ValueError (so the model can be asked to fix it) when one cannot be."""
    facts = growth_facts(spec)
    def walk(x, numeric=False):
        if isinstance(x, dict): return {k: walk(v, k in NUM_KEYS) for k, v in x.items()}
        if isinstance(x, list): return [walk(v, numeric) for v in x]
        if isinstance(x, str) and '{' in x: return _resolve_str(x, facts, numeric)
        return x
    return walk(copy.deepcopy(spec)) if isinstance(spec, dict) else spec

def computed_values(spec):
    """{label: value} of every number the engine will compute for this spec."""
    vals, facts = {}, growth_facts(spec)
    if facts:
        for k in ('amount', 'final', 'plain', 'gap'): vals[k] = facts[k]
    def walk(x):
        if isinstance(x, dict): [walk(v) for v in x.values()]
        elif isinstance(x, list): [walk(v) for v in x]
        elif isinstance(x, str):
            for m in FORMULA.finditer(x): vals[m.group(0)] = _formula(m)
    walk(spec); return vals

_DOLLAR = re.compile(r'\$\s?(\d[\d,]*\.?\d*)\s?(k|m|thousand|million)?\b', re.I)
def near_misses(spec, tol=(0.005, 0.12)):
    """Hand-written amounts that are within 12% of a computed value but not within 0.5% of it."""
    vals, out = computed_values(spec), []
    if not vals: return out
    def check(v, shown):
        for name, ref in vals.items():
            if ref > 0 and tol[0] < abs(v - ref) / ref <= tol[1]:
                hint = '{' + name + '}' if name in ('final', 'plain', 'gap', 'amount') else name
                out.append(f'"{shown}" is close to {money(ref)} ({name}) but not equal. Never do arithmetic yourself: write {hint} instead (placeholders: {{final}} {{plain}} {{gap}} {{amount}} {{rate}} {{years}} {{multiple}}, or {{fv:amount,rate,years}} / {{sv:amount,rate,years}} for any other case)')
                return
    def walk(x, numeric=False):
        if isinstance(x, dict): [walk(v, k in NUM_KEYS) for k, v in x.items()]
        elif isinstance(x, list): [walk(v, numeric) for v in x]
        elif isinstance(x, str) and not ANY.search(x):
            for m in _DOLLAR.finditer(x):
                v = float(m.group(1).replace(',', '') or 0); u = (m.group(2) or '').lower(); v *= {'k': 1e3, 'thousand': 1e3, 'm': 1e6, 'million': 1e6}.get(u, 1)
                check(v, m.group(0).strip())
        elif isinstance(x, (int, float)) and numeric and not isinstance(x, bool): check(float(x), f'{x:g}')
    walk(spec); return list(dict.fromkeys(out))
