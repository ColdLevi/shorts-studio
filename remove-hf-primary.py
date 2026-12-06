import re, sys
p = '.github/workflows/make-short.yml'
lines = open(p).read().split('\n')
s = next((i for i, l in enumerate(lines) if re.match(r'^\s*- name: Render with HyperFrames \(primary\)', l)), None)
if s is None:
    sys.exit('HyperFrames step not found, nothing to remove')
ind = re.match(r'^(\s*)', lines[s]).group(1)
e = s + 1
while e < len(lines):
    l = lines[e]
    if l.startswith(ind + '- '):
        break
    if l.strip() and len(re.match(r'^(\s*)', l).group(1)) < len(ind):
        break
    e += 1
del lines[s:e]
pat = re.compile(r"^(\s*)if:\s*\$\{\{\s*steps\.hf\.outcome != 'success'\s*(?:&&\s*\((.*)\))?\s*\}\}\s*$")
out = []
for l in lines:
    if 'steps.hf' in l:
        m = pat.match(l)
        if not m:
            sys.exit('unrecognised reference to steps.hf, edit by hand: ' + l.strip())
        if m.group(2):
            out.append('%sif: %s' % (m.group(1), m.group(2)))
        continue
    out.append(l)
open(p, 'w').write('\n'.join(out))
print('removed HyperFrames step and its conditions')
