import sys, shutil, subprocess
DRY = '--dry-run' in sys.argv
S = 'tools/sound_pass.py'
src = open(S).read()
if '_pk(' in src:
    print('already installed. Nothing was changed.'); sys.exit(0)

A = 'import json, os, re, sys\n'
B = '_NUM = re.compile(r"\\d")\n'
C = '    old = [s for s in tr.get("sfx") or []'
D = '"src": SFX_DIR + e[1] + ".wav"'
E = '"volume": VOL[e[1]]'
for n, a in (('import', A), ('_NUM', B), ('old line', C), ('src', D), ('volume', E)):
    if src.count(a) != 1:
        print('x anchor "%s" matched %d times (need 1). Nothing was changed.' % (n, src.count(a))); sys.exit(1)

HELP = B + '''
CL = "library/sfx/clips/"
VARIANTS = {
    "whoosh_fast": [(CL + "whoosh-soft.mp3", 0.85)],
    "whoosh_soft": [(CL + "whoosh-soft.mp3", 0.85), (CL + "whoosh-wind.mp3", 0.85)],
    "swish": [(CL + "whoosh-wind.mp3", 0.6)],
    "hit_low": [(CL + "impact-soft.mp3", 0.85), (CL + "impact-deep-soft.mp3", 0.7)],
    "tick": [(CL + "ui-click-soft.mp3", 0.9)],
    "pop": [(CL + "pop-reveal.mp3", 0.85)],
    "riser": [(CL + "riser-soft.mp3", 0.85)],
}


def _pk(name, n, seed):
    key = (name, n)
    if key in _pk.memo:
        return _pk.memo[key]
    k = _pk.cnt.get(name, 0)
    _pk.cnt[name] = k + 1
    root = getattr(TL, "ROOT", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    opts = [(SFX_DIR + name + ".wav", 1.0)] + [o for o in VARIANTS.get(name, []) if os.path.exists(os.path.join(root, "media", o[0]))]
    _pk.memo[key] = opts[(seed + k) % len(opts)]
    return _pk.memo[key]


_pk.memo, _pk.cnt = {}, {}
'''
SEED = '''    _pk.memo.clear(); _pk.cnt.clear()
    _seed = zlib.crc32(str((vis[0].get("narration") or vis[0].get("id") or "") + str(len(vis))).encode())
''' + C

new = src.replace(A, 'import json, os, re, sys, zlib\n', 1).replace(B, HELP, 1).replace(C, SEED, 1)
new = new.replace(D, '"src": _pk(e[1], n, _seed)[0]', 1).replace(E, '"volume": round(VOL[e[1]] * _pk(e[1], n, _seed)[1], 3)', 1)

print('plan: 5 edits to tools/sound_pass.py (rotate generated and catalog sounds)')
if DRY:
    print('dry run: nothing written.'); sys.exit(0)
shutil.copy2(S, S + '.bak-sfxvar')
open(S, 'w').write(new)
r = subprocess.run([sys.executable, '-m', 'py_compile', S], capture_output=True, text=True)
if r.returncode != 0:
    shutil.copy2(S + '.bak-sfxvar', S)
    print('x syntax check failed, rolled back.\n' + r.stderr[:400]); sys.exit(1)
print('DONE. py_compile passes.')
print('Undo: cp tools/sound_pass.py.bak-sfxvar tools/sound_pass.py')
