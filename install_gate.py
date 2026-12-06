import sys, shutil, subprocess
DRY = '--dry-run' in sys.argv
F = 'tools/identify.py'
src = open(F).read()
if 'Still not showing the line' in src:
    print('already installed. Nothing was changed.'); sys.exit(0)

E = [
 ('threshold', 'if d["match"] <= 2:\n        why.append("does not show the line")',
  'if d["match"] <= 3:\n        why.append("does not show the line")'),
 ('cap', '    fix = flagged[:cap]\n',
  '    fix = flagged[:cap]\n    fix_ids = {f[1]["id"] for f in fix}\n'
  '    for f in flagged:\n        if f[1]["id"] not in fix_ids and idn["clips"][f[1]["id"]]["match"] <= 2 and len(fix) < 8:\n'
  '            fix.append(f); fix_ids.add(f[1]["id"])\n'),
 ('kept list', '    for _, c, why in flagged[cap:]:\n',
  '    for _, c, why in [f for f in flagged if f[1]["id"] not in fix_ids]:\n'),
 ('filler ban', 'add.append("One clear subject. No text, no letters',
  'add.append("Only things the line names: no butterflies, flowers, animals, particles or decorative filler. One clear subject. No text, no letters'),
 ('report', '    lines = ["Picture check: %s" % meta["identify"]["summary"]] + ["- " + n for n in notes[:10]]\n',
  '    lines = ["Picture check: %s" % meta["identify"]["summary"]] + ["- " + n for n in notes[:10]]\n'
  '    narr = {c["id"]: c.get("narration") for c in (t["tracks"].get("visuals") or [])}\n'
  '    bad = [(k, v) for k, v in idn["clips"].items() if v.get("match", 5) <= 2]\n'
  '    if bad:\n'
  '        lines.append("Still not showing the line (check before posting):")\n'
  '        lines += ["- %s: \\"%s\\" shows %s" % (k, short(narr.get(k), 8), v.get("subject") or "?") for k, v in bad[:6]]\n'
  '        notes.append("unresolved")\n'),
]
new = src
for name, old, rep in E:
    if new.count(old) != 1:
        print('x anchor "%s" matched %d times (need 1). Nothing was changed.' % (name, new.count(old))); sys.exit(1)
    new = new.replace(old, rep, 1)
print('plan: 5 edits to tools/identify.py')
if DRY:
    print('dry run: nothing written.'); sys.exit(0)
shutil.copy2(F, F + '.bak-gate')
open(F, 'w').write(new)
r = subprocess.run([sys.executable, '-m', 'py_compile', F], capture_output=True, text=True)
if r.returncode != 0:
    shutil.copy2(F + '.bak-gate', F)
    print('x syntax check failed, rolled back.\n' + r.stderr[:400]); sys.exit(1)
print('DONE. py_compile passes.')
print('Undo: cp tools/identify.py.bak-gate tools/identify.py')
