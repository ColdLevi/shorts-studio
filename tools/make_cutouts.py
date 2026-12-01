#!/usr/bin/env python3
"""Subject cutouts for depth-text layers: writes <image>_cut.png and sets layer.cutout in the project timeline.
Runs in GitHub Actions only (needs rembg). Never fails the build: bad cutouts are skipped.
Hardened: one model session for all images, smaller working images (alpha is scaled back up),
a cap on how many layers are cut, and a time budget."""
import gc, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import timeline as TL

MAX_LAYERS = int(os.environ.get("CUTOUT_MAX", "8"))
MAX_SIDE = int(os.environ.get("CUTOUT_MAX_SIDE", "1024"))
BUDGET_S = int(os.environ.get("CUTOUT_BUDGET_S", "240"))

t0 = time.time()
pid = sys.argv[1]
tp = os.path.join(TL.project_dir(pid), "timeline.json")
t = json.load(open(tp))
layers = [l for l in (t.get("tracks", {}).get("layers") or []) if l.get("kind") == "depth-text" and l.get("src") and not l.get("cutout")]
if not layers:
    print("no depth-text layers, nothing to cut")
    sys.exit(0)
if len(layers) > MAX_LAYERS:
    print("cutting %d of %d layers (CUTOUT_MAX), the rest go without a cutout" % (MAX_LAYERS, len(layers)))
    layers = layers[:MAX_LAYERS]

from PIL import Image
from rembg import new_session, remove
session = new_session(os.getenv("REMBG_MODEL", "u2net"))
changed = False
try:
    for l in layers:
        if time.time() - t0 > BUDGET_S:
            print("cutout time budget reached, the remaining layers go without a cutout")
            break
        p = TL.asset_path(pid, l["src"])
        if not p or not os.path.exists(p):
            print("missing", l["src"]); continue
        out_rel = os.path.splitext(l["src"])[0] + "_cut.png"
        out = TL.asset_path(pid, out_rel)
        try:
            im = Image.open(p).convert("RGB")
            w, h = im.size
            scale = min(1.0, MAX_SIDE / float(max(w, h)))
            small = im if scale == 1.0 else im.resize((max(1, round(w * scale)), max(1, round(h * scale))), Image.LANCZOS)
            a = remove(small, session=session).getchannel("A")
            if scale != 1.0:
                a = a.resize((w, h), Image.LANCZOS)
            hist = a.histogram()
            cover = sum(hist[128:]) / float(sum(hist) or 1)
            if not (0.04 <= cover <= 0.75):
                print("cutout rejected (subject covers %.0f%%):" % (cover * 100), l["src"]); continue
            cut = im.convert("RGBA")
            cut.putalpha(a)
            cut.save(out)
            l["cutout"] = out_rel
            changed = True
            print("cutout ok (%.0f%% subject):" % (cover * 100), out_rel)
        except Exception as e:
            print("cutout failed (ignored):", e)
        gc.collect()
finally:
    if changed:
        json.dump(t, open(tp, "w"), indent=1, ensure_ascii=False)
