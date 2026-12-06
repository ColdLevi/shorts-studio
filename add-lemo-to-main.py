import json, subprocess, os, sys
def git(*a):
    return subprocess.run(['git'] + list(a), capture_output=True, text=True, check=True).stdout
names = [n for n in git('ls-tree', '-r', '--name-only', 'origin/boards', 'styles/').split('\n')
         if n.startswith('styles/lemo-') and n.endswith('.json')]
copied = kept = 0
for n in names:
    if os.path.exists(n):
        kept += 1
        continue
    open(n, 'w').write(git('show', 'origin/boards:' + n))
    copied += 1
theirs = json.loads(git('show', 'origin/boards:styles/index.json'))['styles']
data = json.load(open('styles/index.json'))
mine = data['styles']
added = 0
for k, v in theirs.items():
    if v.get('source') == 'lemo-opuscar' and k not in mine:
        mine[k] = v
        added += 1
json.dump(data, open('styles/index.json', 'w'), indent=2, ensure_ascii=False)
print('style files added:', copied, '| kept main\'s own:', kept, '| index entries added:', added)
