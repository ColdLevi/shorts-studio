"""Real-browser check of each scene's art, using the engine's own colour and size rules.
Never blocks a run: if the browser is unavailable it logs why and returns no findings.
Thresholds are starting values."""
import io
import re

BOX = 420            # recipes.js: art box = 0.6 * 700px hero
PAD = 105
MIN_SPAN, MAX_OFF, MIN_CONTRAST, MAX_FAINT, MIN_INK = 0.55, 0.12, 3.0, 0.35, 0.025


def _rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def _lum(c):
    f = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (f(v / 255) for v in c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contrast(a, b):
    x, y = sorted((_lum(a), _lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def scene_colours(pal, scene):
    """Mirror of resolve() and addArt() in recipes.js (the inner disc is hidden when art shows)."""
    p = {k: _rgb(v) for k, v in pal.items()}
    bg = p.get(scene.get("bg"), p["ink"])
    fg = p["paper"] if _contrast(bg, p["paper"]) >= _contrast(bg, p["ink"]) else p["ink"]
    tone = p.get(scene.get("tone"), p["accent"])
    if _contrast(bg, tone) < 2.2:
        tone = fg
    art = p["paper"] if _contrast(tone, p["paper"]) >= _contrast(tone, p["ink"]) else p["ink"]
    return dict(p, fg=art, tone=tone), tone


def measure(img, tone):
    mask = img.getchannel("A").point(lambda a: 255 if a > 40 else 0)
    box = mask.getbbox()
    if not box:
        return ["the drawing is invisible (nothing is painted)"]
    left, top, right, bottom = (v - PAD for v in box)
    span = max(right - left, bottom - top) / BOX
    off = max(abs((left + right) / 2 - BOX / 2), abs((top + bottom) / 2 - BOX / 2)) / BOX
    total = faint = 0
    px = img.load()
    for y in range(box[1], box[3]):
        for x in range(box[0], box[2]):
            r, g, b, a = px[x, y]
            if a <= 40:
                continue
            seen = tuple(c * a / 255 + u * (1 - a / 255) for c, u in zip((r, g, b), tone))
            total += 1
            faint += _contrast(seen, tone) < MIN_CONTRAST
    out = []
    if span < MIN_SPAN:
        out.append(f"the drawing is too small (spans {span:.0%} of its box, needs {MIN_SPAN:.0%}); fill the viewBox")
    if off > MAX_OFF:
        out.append(f"the drawing is off-centre by {off:.0%}; centre it in the viewBox")
    if left < -4 or top < -4 or right > BOX + 4 or bottom > BOX + 4:
        out.append("the drawing spills outside its box; keep everything inside the viewBox")
    if faint / total > MAX_FAINT:
        out.append(f"{faint / total:.0%} of the drawing is hard to see on the hero; "
                   "use currentColor, or change this scene's tone")
    if total / BOX ** 2 < MIN_INK:
        out.append("the drawing is too thin to read on a phone; use thicker strokes or filled shapes")
    return out


def check_story(story, log=print, env=None):
    """Returns a list of 'scene N: ...' findings for scenes that carry art."""
    scenes = [(i, s) for i, s in enumerate(story["scenes"]) if s.get("artSvg")]
    if not scenes:
        return []
    try:
        from PIL import Image
        from playwright.sync_api import sync_playwright
        found = []
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", env=env, args=["--no-sandbox"])
            ctx = browser.new_context(java_script_enabled=False, viewport={"width": BOX + 2 * PAD, "height": BOX + 2 * PAD})
            ctx.route("**/*", lambda route: route.abort())
            page = ctx.new_page()
            for i, s in scenes:
                cols, tone = scene_colours(story["palette"], s)
                hexes = {k: "#%02x%02x%02x" % v for k, v in cols.items()}
                svg = re.sub(r"@(fg|tone|accent|paper|ink|soft)", lambda m: hexes[m.group(1)], s["artSvg"])
                page.set_content(
                    "<style>html,body{margin:0;background:transparent}"
                    f"#b{{position:absolute;left:{PAD}px;top:{PAD}px;width:{BOX}px;height:{BOX}px;color:{hexes['fg']}}}"
                    f"#b>svg{{display:block;width:100%;height:100%;overflow:visible}}</style><div id=b>{svg}</div>")
                img = Image.open(io.BytesIO(page.screenshot(omit_background=True))).convert("RGBA")
                found += [f"scene {i + 1}: {msg}" for msg in measure(img, tone)]
            browser.close()
        log(f"art check: {len(scenes)} drawing(s) measured, {len(found)} finding(s)")
        return found
    except Exception as e:  # noqa: BLE001  (a broken checker must not kill a video)
        log(f"art check skipped: {str(e)[:200]}")
        return []
