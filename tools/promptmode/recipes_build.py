"""Storyboard validation and HTML assembly for recipe mode.

The model only supplies DATA (palette, shapes, recipe names, words). The animation code lives in
recipes.js, which this module inlines. No model-written code is ever executed in this mode.
"""
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent
SHAPES = ["circle", "squircle", "square", "diamond", "hexagon", "triangle", "star", "blob"]
RECIPES = ["orbit", "split", "push", "scan", "smear", "ripple", "layers", "flow", "compound", "spread"]
SLOTS = ["ink", "soft", "paper", "accent"]
DIRS = ["left", "right", "up", "down"]
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


def _lum(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    l1, l2 = sorted((_lum(a), _lum(b)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def extract_json(text):
    text = text.strip()
    text = re.sub(r"^```[a-zA-Z]*[ \t]*\n", "", text)
    text = re.sub(r"\n```\s*$", "", text)
    return text.strip()


FIN_RECIPES = ("compound", "spread")   # finance scenes (see install_finance_recipes.py)


def _fnum(v, lo, hi, d):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return d
    if x != x:   # NaN
        return d
    return max(lo, min(hi, x))


def validate_storyboard(text, n):
    """Returns (clean_story or None, [problems])."""
    try:
        data = json.loads(extract_json(text))
    except Exception as e:  # noqa: BLE001
        return None, [f"the STORYBOARD is not valid JSON ({e})"]
    errs = []
    pal = data.get("palette") or {}
    clean_pal = {}
    for k in SLOTS:
        v = pal.get(k)
        if not isinstance(v, str) or not HEX.match(v):
            errs.append(f'palette.{k} must be a hex colour like "#0b0f1a"')
        else:
            clean_pal[k] = v.lower()
    if len(clean_pal) == 4:
        if contrast(clean_pal["ink"], clean_pal["paper"]) < 7:
            errs.append("palette: ink and paper need strong contrast (ratio 7 or more): make ink very dark and paper very light")
        if contrast(clean_pal["accent"], clean_pal["ink"]) < 3:
            errs.append("palette: accent must stand out against ink (contrast 3 or more)")
        if contrast(clean_pal["soft"], clean_pal["ink"]) < 1.1 or contrast(clean_pal["soft"], clean_pal["ink"]) > 5:
            errs.append("palette: soft should be a slightly lighter shade of ink (a mid-dark tone), not equal to it and not bright")
    scenes_in = data.get("scenes")
    if not isinstance(scenes_in, list) or len(scenes_in) != n:
        errs.append(f"scenes must be a list with exactly {n} entries (one per spoken line)")
        return None, errs
    scenes = []
    for i, s in enumerate(scenes_in):
        if not isinstance(s, dict):
            errs.append(f"scene {i + 1} must be an object")
            continue
        out = {}
        if s.get("recipe") not in RECIPES:
            errs.append(f"scene {i + 1}: recipe must be one of {RECIPES}")
        out["recipe"] = s.get("recipe")
        if s.get("shape") not in SHAPES:
            errs.append(f"scene {i + 1}: shape must be one of {SHAPES}")
        out["shape"] = s.get("shape")
        if s.get("shape2") is not None:
            if s["shape2"] not in SHAPES:
                errs.append(f"scene {i + 1}: shape2 must be one of {SHAPES}")
            else:
                out["shape2"] = s["shape2"]
        out["bg"] = s.get("bg", "ink")
        if out["bg"] not in SLOTS:
            errs.append(f"scene {i + 1}: bg must be one of {SLOTS}")
        out["tone"] = s.get("tone", "accent")
        if out["tone"] not in SLOTS:
            errs.append(f"scene {i + 1}: tone must be one of {SLOTS}")
        out["dir"] = s.get("dir", "right")
        if out["dir"] not in DIRS:
            errs.append(f"scene {i + 1}: dir must be one of {DIRS}")
        cnt = s.get("count", 5)
        if not isinstance(cnt, int) or not 3 <= cnt <= 8:
            errs.append(f"scene {i + 1}: count must be an integer from 3 to 8")
            cnt = 5
        out["count"] = cnt
        art = s.get("art")
        if art is not None:
            if not isinstance(art, dict) or bool(art.get("icon")) == bool(art.get("svg")):
                errs.append(f'scene {i + 1}: art must have exactly one of "icon" or "svg"')
            elif art.get("icon"):
                qs = art["icon"] if isinstance(art["icon"], list) else [art["icon"]]
                qs = [re.sub(r"[^a-z0-9 -]", "", str(q).lower()).strip() for q in qs][:2]
                if not qs or any(not 2 <= len(q) <= 30 for q in qs):
                    errs.append(f'scene {i + 1}: art.icon must be 1 or 2 short English words, e.g. "eye"')
                else:
                    out["art"] = {"icon": qs}
            elif isinstance(art.get("svg"), str):
                out["art"] = {"svg": art["svg"]}
            else:
                errs.append(f'scene {i + 1}: art.svg must be a string')
        word = s.get("word")
        if word:
            ws = [re.sub(r"[^A-Za-z0-9?!.,'%&+-]", "", w) for w in str(word).split()]
            ws = [w for w in ws if w]
            if not ws or len(ws) > 3 or any(len(w) > 9 for w in ws):
                errs.append(f"scene {i + 1}: word must be 1 to 3 words of at most 9 letters each")
            else:
                out["word"] = " ".join(ws)
        if out["recipe"] in FIN_RECIPES:
            fin = s.get("fin") if isinstance(s.get("fin"), dict) else {}
            amount = _fnum(fin.get("amount"), 1, 1e7, 1000)
            if out["recipe"] == "compound":
                out["fin"] = {"amount": amount, "rate": _fnum(fin.get("rate"), 0.1, 50, 7), "years": int(_fnum(fin.get("years"), 2, 60, 30))}
            else:
                loan = _fnum(fin.get("loan"), 0.1, 99, 7)
                out["fin"] = {"amount": amount, "loan": loan, "save": min(_fnum(fin.get("save"), 0, 99, 1), loan)}
        scenes.append(out)
    if errs:
        return None, errs
    if n >= 4 and len({s["recipe"] for s in scenes}) < 3:
        errs.append("use at least 3 different recipes across the scenes")
    for r in RECIPES:
        if sum(1 for s in scenes if s["recipe"] == r) > 3:
            errs.append(f"recipe '{r}' is used more than 3 times; vary the scenes")
    for a, b in zip(scenes, scenes[1:]):
        if a["recipe"] == b["recipe"] and a["shape"] == b["shape"]:
            errs.append("two neighbouring scenes use the same recipe AND the same shape; change one of them")
            break
    if len({s["bg"] for s in scenes}) < 2:
        errs.append("use at least 2 different bg colours across the scenes")
    need = (n + 1) // 2
    if sum(1 for s in scenes if s.get("art") or s.get("recipe") in FIN_RECIPES) < need:
        errs.append(f"at least {need} of the {n} scenes need an \"art\" (an icon or a drawn svg) that shows what the line talks about")
    if sum(1 for s in scenes if s.get("word")) > max(2, int(n * 0.7)):
        errs.append("too many scenes carry a word; keep words for the key moments only")
    if errs:
        return None, errs
    return {"palette": clean_pal, "scenes": scenes}, []


def _js(obj):
    return json.dumps(obj, separators=(",", ":")).replace("</", "<\\/")


def assemble(story, timings, gsap_url, comp_id="prompt-video"):
    fps = timings["fps"]
    total = round(timings["total"] / fps, 3)
    S = [{"start": round(s["start"] / fps, 3), "dur": round(s["dur"] / fps, 3),
          "speakFrom": round(s["speakFrom"] / fps, 3), "speakFor": round(s["speakFor"] / fps, 3)}
         for s in timings["scenes"]]
    pal = story["palette"]
    markers = "\n".join(
        f'  <div class="scene clip" data-scene="{i}" data-start="{s["start"]}" '
        f'data-duration="{s["dur"]}" data-track-index="0"></div>' for i, s in enumerate(S))
    recipes_js = (HERE / "recipes.js").read_text()
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<script src="{gsap_url}"></script>
<style>
:root{{--ink:{pal['ink']};--soft:{pal['soft']};--paper:{pal['paper']};--accent:{pal['accent']}}}
html,body{{margin:0;background:var(--ink)}}
#stage{{position:relative;width:{timings['width']}px;height:{timings['height']}px;overflow:hidden;font-family:"Inter","DejaVu Sans",sans-serif}}
.scene{{position:absolute;inset:0;opacity:0;pointer-events:none}}
</style>
</head>
<body>
<div id="stage" data-composition-id="{comp_id}" data-start="0" data-width="{timings['width']}" data-height="{timings['height']}" data-duration="{total}">
{markers}
</div>
<script>window.SCENES={_js(S)};window.STORY={_js(story)};</script>
<script>
{recipes_js}
</script>
<script>
var tl = PMR.build(window.STORY, window.SCENES, {total});
window.__timelines = window.__timelines || {{}};
window.__timelines["{comp_id}"] = tl;
</script>
</body>
</html>
"""
