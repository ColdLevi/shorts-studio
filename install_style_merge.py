import sys, os, json, shutil
DRY = '--dry-run' in sys.argv
TAG = '.bak-merge'
DROP = ['upload-8', 'youtube-1', 'upload-5']
if not os.path.isdir('styles'):
    print('x run this from ~/shorts-studio. Nothing was changed.'); sys.exit(1)
need = ['styles/fastedit.json', 'styles/fastedit2.json', 'styles/index.json'] + ['styles/%s.json' % d for d in DROP]
miss = [p for p in need if not os.path.exists(p)]
if miss:
    print('x missing: %s. Nothing was changed.' % ', '.join(miss)); sys.exit(1)

a = json.load(open('styles/fastedit.json')); b = json.load(open('styles/fastedit2.json'))
def join(x, y):
    x = (x or '').strip(); y = (y or '').strip()
    if not y or y in x: return x
    if not x: return y
    return (x if x.endswith('.') else x + '.') + ' ' + y
a['image_style'] = join(a.get('image_style'), b.get('image_style'))
a['writer_notes'] = join(a.get('writer_notes'), b.get('writer_notes'))
a['triggers'] = list(dict.fromkeys((a.get('triggers') or ['fastedit']) + (b.get('triggers') or []) + ['fastedit2']))
a['merged_from'] = ['fastedit', 'fastedit2']
a['category'] = 'promo'

idx = json.load(open('styles/index.json'))
gone = set(DROP + ['fastedit2'])
idx['styles'] = [e for e in idx.get('styles', []) if str(e.get('id') or e.get('name')) not in gone]
for e in idx['styles']:
    if str(e.get('id') or e.get('name')) == 'fastedit':
        e['triggers'] = list(dict.fromkeys((e.get('triggers') or []) + ['fastedit2']))

print('plan: merge fastedit2 into fastedit; archive %s' % ', '.join(['fastedit2'] + DROP))
print('index keeps %d styles' % len(idx['styles']))
if DRY:
    print('dry run: nothing written.'); sys.exit(0)

moved = []
def undo():
    for src, dst in moved:
        shutil.move(dst, src)
    for p in ('styles/fastedit.json', 'styles/index.json'):
        if os.path.exists(p + TAG): shutil.copy2(p + TAG, p)
    print('rolled back')
try:
    for p in ('styles/fastedit.json', 'styles/index.json'):
        shutil.copy2(p, p + TAG)
    json.dump(a, open('styles/fastedit.json', 'w'), indent=2, ensure_ascii=False); open('styles/fastedit.json', 'a').write('\n')
    json.dump(idx, open('styles/index.json', 'w'), indent=2, ensure_ascii=False); open('styles/index.json', 'a').write('\n')
    os.makedirs('styles/_archive', exist_ok=True)
    for sid in ['fastedit2'] + DROP:
        src, dst = 'styles/%s.json' % sid, 'styles/_archive/%s.json' % sid
        shutil.move(src, dst); moved.append((src, dst))
    left = [f for f in os.listdir('styles') if f.endswith('.json') and f not in ('index.json', '_template.json')]
    for f in left: json.load(open('styles/' + f))
except Exception as e:
    print('x failed:', e); undo(); sys.exit(1)
print('DONE. %d learned styles left: %s' % (len(left), ', '.join(sorted(x[:-5] for x in left))))
print('Undo: move styles/_archive/*.json back to styles/, and copy the *%s files over fastedit.json and index.json.' % TAG)
