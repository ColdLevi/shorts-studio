import sys, re, json, os, shutil, subprocess
DRY = '--dry-run' in sys.argv
TAG = '.bak-categories'
CAT = {'fastedit': 'promo', 'fastedit2': 'promo', 'upload-8': 'promo',
       'upload-3': 'explainer', 'youtu-2': 'explainer',
       'youtu-4': 'story', 'upload-6': 'mood', 'upload-7': 'mood',
       'upload-5': 'character', 'youtube-1': 'character'}
if not os.path.isdir('styles') or not os.path.exists('tools/timeline.py'):
    print('x run this from ~/shorts-studio. Nothing was changed.'); sys.exit(1)

writes = {}  # path -> new text

# 1. duplicate "documentary" preset: drop the first (plain) one, the recipe one below it is what runs today
T = 'tools/timeline.py'
src = open(T).read()
pat = r'[ \t]*"documentary": \{"caption": \{"preset": "clean"[^\n]*\n[^\n]*"progress_bar": False\},[ \t]*\n'
if len(re.findall(pat, src)) != 1:
    print('x duplicate documentary anchor did not match exactly once. Nothing was changed.'); sys.exit(1)
new = re.sub(pat, '', src, count=1)
if len(re.findall(r'^\s*"documentary": \{', new, re.M)) != 1:
    print('x documentary check failed. Nothing was changed.'); sys.exit(1)
writes[T] = new

# 2. category on each learned style + the index
for f in sorted(os.listdir('styles')):
    if not f.endswith('.json') or f in ('index.json', '_template.json'):
        continue
    sid = f[:-5]
    p = 'styles/' + f
    d = json.load(open(p))
    c = CAT.get(str(d.get('id') or sid))
    if not c:
        print('skip (no category planned):', f); continue
    if d.get('category') != c:
        d['category'] = c
        writes[p] = json.dumps(d, indent=2, ensure_ascii=False) + '\n'
ip = 'styles/index.json'
idx = json.load(open(ip))
ch = 0
for e in idx.get('styles', []):
    c = CAT.get(str(e.get('id') or e.get('name')))
    if c and e.get('category') != c:
        e['category'] = c; ch += 1
if ch:
    writes[ip] = json.dumps(idx, indent=2, ensure_ascii=False) + '\n'

print('plan: %d files change: %s' % (len(writes), ', '.join(sorted(writes))))
if DRY:
    print('dry run: nothing written.'); sys.exit(0)

done = []
def undo():
    for p in done:
        shutil.copy2(p + TAG, p)
    print('rolled back')
try:
    for p, text in writes.items():
        shutil.copy2(p, p + TAG); done.append(p)
        open(p, 'w').write(text)
    r = subprocess.run(['python3', '-m', 'py_compile', T], capture_output=True, text=True)
    if r.returncode: raise RuntimeError(r.stderr[:300])
    for p in writes:
        if p.endswith('.json'): json.load(open(p))
except Exception as e:
    print('x failed:', e); undo(); sys.exit(1)
print('DONE. documentary duplicate removed, categories added.')
print('Undo: copy each *%s file back over its original.' % TAG)
