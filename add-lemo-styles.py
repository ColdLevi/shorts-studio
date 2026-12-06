import json, os, re, shutil, sys, time
root = 'vendor/lemo-opuscar'
sdir = os.path.join(root, 'styles')
idx_path = 'styles/index.json'
if not os.path.isdir(sdir):
    sys.exit('missing ' + sdir)

def clean(t):
    t = re.sub(r'[`*_|#>]', ' ', t)
    t = re.sub(r'\s+', ' ', t).strip(' -—:.')
    return t[:160]

agents = ''
ap = os.path.join(root, 'AGENTS.md')
if os.path.isfile(ap):
    agents = open(ap, encoding='utf-8', errors='ignore').read().split('\n')

def from_agents(slug):
    for l in agents or []:
        if re.search(r'(`|\|\s*)' + re.escape(slug) + r'(`|\s*\|)', l):
            rest = re.sub(r'.*?' + re.escape(slug) + r'[`\s|]*', '', l, count=1)
            c = clean(rest)
            if len(c) > 8:
                return c
    return ''

def from_dir(path):
    for n in ('README.md', 'STYLE.md', 'style.md', 'AGENTS.md', 'DESIGN.md'):
        f = os.path.join(path, n)
        if os.path.isfile(f):
            for l in open(f, encoding='utf-8', errors='ignore'):
                if l.strip() and not l.lstrip().startswith(('#', '---', '<')):
                    c = clean(l)
                    if len(c) > 8:
                        return c
    return ''

data = json.load(open(idx_path))
styles = data['styles']
shutil.copy(idx_path, idx_path + '.pre-lemo')
now = int(time.time() * 1000)
added = 0
for d in sorted(os.listdir(sdir)):
    p = os.path.join(sdir, d)
    if not os.path.isdir(p) or d.startswith(('_', '.')):
        continue
    key = 'lemo-' + d
    if key in styles:
        continue
    summary = from_agents(d) or from_dir(p) or 'Lemo-opuscar film style: ' + d.replace('-', ' ')
    styles[key] = {
        'name': d.replace('-', ' ').title(),
        'base': '',
        'summary': summary,
        'learned_at': now,
        'source': 'lemo-opuscar',
    }
    added += 1
json.dump(data, open(idx_path, 'w'), indent=2, ensure_ascii=False)
json.load(open(idx_path))
print('added', added, 'lemo styles; total', len(styles))
