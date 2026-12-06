import glob, json
done = kept = 0
for f in sorted(glob.glob('styles/lemo-*.json')):
    d = json.load(open(f))
    if d.get('image_style'):
        kept += 1
        continue
    t = d.get('style_tokens') or {}
    pal = ', '.join(t.get('palette') or [])
    s = (d.get('summary') or d.get('name') or '').strip().rstrip('.')
    d['image_style'] = ('%s. Color palette %s, accent %s. Consistent look across every frame, no text, no logos.'
                        % (s, pal, t.get('accent', ''))).replace(' , accent .', '.')[:420]
    json.dump(d, open(f, 'w'), indent=2, ensure_ascii=False)
    done += 1
print('image_style added:', done, '| already had one:', kept)
