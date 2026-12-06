import sys, re, shutil, subprocess
DRY = '--dry-run' in sys.argv
T, S = 'tools/timeline.py', 'tools/sound_pass.py'
ts, ss = open(T).read(), open(S).read()
if '_ptxt' in ts:
    print('already installed. Nothing was changed.'); sys.exit(0)

pat = r'^([ \t]*)icon = next\(\(ic for rx, ic in _ICONS2 if re\.search\(rx, low\)\), None\)[ \t]*$'
if len(re.findall(pat, ts, re.M)) != 1:
    print('x icon line matched %d times (need 1). Nothing was changed.' % len(re.findall(pat, ts, re.M))); sys.exit(1)
new_ts = re.sub(pat, lambda m: m.group(1) + '_ptxt = str((c.get("gen") or {}).get("prompt") or "").lower()\n' + m.group(1) +
                'icon = next((ic for rx, ic in _ICONS2 if re.search(rx, low) and not re.search(rx, _ptxt)), None)', ts, count=1, flags=re.M)

E = [('cap', 'cap = max(3, int(dur / 2.2))', 'cap = max(2, int(dur / 6))'),
     ('gap', 'if keep and e[0] - keep[-1][0] < 0.45:', 'if keep and e[0] - keep[-1][0] < 1.0:')]
new_ss = ss
for n, a, b in E:
    if new_ss.count(a) != 1:
        print('x anchor "%s" matched %d times (need 1). Nothing was changed.' % (n, new_ss.count(a))); sys.exit(1)
    new_ss = new_ss.replace(a, b, 1)

print('plan: icons skip when the image prompt already shows the thing; SFX cap dur/6, min gap 1.0 s')
if DRY:
    print('dry run: nothing written.'); sys.exit(0)
shutil.copy2(T, T + '.bak-iconsfx'); shutil.copy2(S, S + '.bak-iconsfx')
open(T, 'w').write(new_ts); open(S, 'w').write(new_ss)
for f in (T, S):
    r = subprocess.run([sys.executable, '-m', 'py_compile', f], capture_output=True, text=True)
    if r.returncode != 0:
        shutil.copy2(T + '.bak-iconsfx', T); shutil.copy2(S + '.bak-iconsfx', S)
        print('x syntax check failed in %s, rolled back.\n%s' % (f, r.stderr[:300])); sys.exit(1)
print('DONE. py_compile passes on both files.')
print('Undo: copy each *.bak-iconsfx file back over its original.')
