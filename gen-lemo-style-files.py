import colorsys, json, os, re, sys
root = 'vendor/lemo-opuscar/styles'
idx = json.load(open('styles/index.json'))['styles']
SAFE = ['Poppins', 'Montserrat', 'Inter', 'Oswald', 'Bebas Neue', 'Playfair Display',
        'Roboto', 'Lato', 'Anton', 'Archivo Black']
HEX = re.compile(r'#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b')

def norm(h):
    h = h.lower()
    return '#' + (''.join(c * 2 for c in h) if len(h) == 3 else h)

def lum(h):
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b

def sat(h):
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return colorsys.rgb_to_hsv(r, g, b)[1]

def read_text(path):
    out, size = [], 0
    for dp, dn, fn in os.walk(path):
        for f in sorted(fn):
            if f.lower().endswith(('.html', '.css', '.js', '.mjs')):
                try:
                    t = open(os.path.join(dp, f), encoding='utf-8', errors='ignore').read(200000)
                except OSError:
                    continue
                out.append(t)
                size += len(t)
                if size > 600000:
                    return '\n'.join(out)
    return '\n'.join(out)

made = skipped = 0
for key, ent in idx.items():
    if ent.get('source') != 'lemo-opuscar':
        continue
    out = 'styles/%s.json' % key
    if os.path.exists(out):
        skipped += 1
        continue
    slug = key[5:]
    text = read_text(os.path.join(root, slug))
    counts = {}
    for m in HEX.finditer(text):
        c = norm(m.group(0)[1:])
        counts[c] = counts.get(c, 0) + 1
    ranked = [c for c, _ in sorted(counts.items(), key=lambda kv: -kv[1])]
    palette = ranked[:3] or ['#111111', '#ffffff', '#ff424d']
    colorful = [c for c in ranked[:10] if sat(c) > 0.35 and 0.12 < lum(c) < 0.9]
    accent = colorful[0] if colorful else '#FF424D'
    avg = sum(lum(c) for c in palette) / len(palette)
    font = 'Poppins'
    low = text.lower()
    for f in SAFE:
        if f.lower() in low:
            font = f
            break
    data = {
        'name': ent.get('name', slug),
        'source': 'lemo-opuscar',
        'summary': ent.get('summary', ''),
        'base': '',
        'format': 'vertical',
        'style_tokens': {
            'caption': {'font': font, 'color': '#111111' if avg > 0.7 else '#FFFFFF', 'highlight': accent},
            'font': font,
            'motion': 'static',
            'fx': {'hold': 1, 'jitter': 0, 'letterbox': 0, 'texture': 'none', 'flicker': False},
            'backdrop': 'none',
            'accent': accent,
            'palette': palette,
            'progress_bar': False,
            'vignette': False,
            'transition': {'type': 'cut', 'duration': 0},
        },
    }
    json.dump(data, open(out, 'w'), indent=2, ensure_ascii=False)
    made += 1
print('wrote', made, 'style files; skipped', skipped)
