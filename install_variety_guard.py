import os, sys

TL = os.path.join("tools", "timeline.py")
ANCHOR = 'notes.append("Left %d beat(s) clean on purpose'
BLOCK = '''if os.environ.get("STUDIO_VARIETY") == "on":      # variety guard: off unless switched on
    try:
        try:
            import variety_guard as _vg
        except ImportError:
            from tools import variety_guard as _vg
        _vlock = {c["id"] for i, c in enumerate(vis)
                  if str((sb[i] if i < len(sb) and isinstance(sb[i], dict) else {}).get("callout") or "").strip()}
        layers, _vn = _vg.enforce(layers, [c["id"] for c in vis], _vlock, window=5, settle=bool(_st))
        notes.extend(_vn)
    except Exception as _e:
        print("variety guard off:", _e)
'''
raw = open(TL, "r", newline="").read()
if "variety_guard" in raw:
    sys.exit("already installed: nothing changed")
nl = "\r\n" if "\r\n" in raw else "\n"
lines = raw.splitlines(keepends=True)
hits = [i for i, l in enumerate(lines) if l.strip().startswith(ANCHOR)]
if len(hits) != 1:
    sys.exit("expected exactly 1 anchor line, found %d: nothing changed" % len(hits))
i = hits[0]
indent = lines[i][: len(lines[i]) - len(lines[i].lstrip())]
block = "".join(indent + b + nl if b.strip() else nl for b in BLOCK.splitlines())
new = "".join(lines[:i]) + block + "".join(lines[i:])
try:
    compile(new, TL, "exec")
except SyntaxError as e:
    sys.exit("syntax check failed, nothing written: %s" % e)
bak = TL + ".pre-variety"
k = 2
while os.path.exists(bak):
    bak = TL + ".pre-variety%d" % k
    k += 1
open(bak, "w", newline="").write(raw)
open(TL, "w", newline="").write(new)
print("backup:", bak, "| inserted before line", i + 1, "| syntax ok | switch: STUDIO_VARIETY=on")
