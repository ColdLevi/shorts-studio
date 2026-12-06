#!/usr/bin/env python3
"""Title card parity: build one test timeline, then compare Remotion and HyperFrames frames. Report only.
  hf_title_compare.py make W H out.json [project]   |   hf_title_compare.py compare remotion.mp4 hf.mp4 outdir"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TIMES = [0.2, 0.5, 0.9, 1.4, 2.0, 3.2]


def make(w, h, out_json, write_project=False):
    t = json.load(open(os.path.join(ROOT, "remotion", "test-timelines", "test_dark_mono.json")))
    t["id"], t["title"], t["duration"] = "hf-title-cmp", "", 4.0
    t["canvas"] = {"width": int(w), "height": int(h), "fps": 30}
    st = t.setdefault("style", {})
    st["fx"] = {"flicker": False, "hold": 0, "jitter": 0, "letterbox": 0, "texture": "none"}
    st["title"] = {"show": False}
    st["backdrop"] = "none"
    st["motion"] = "static"
    tr = t.setdefault("tracks", {})
    for k in list(tr):
        if isinstance(tr[k], list):
            tr[k] = []
    tr["visuals"] = [{"id": "v1", "start": 0, "end": 4.0, "narration": "", "kind": "graphic",
                      "graphic": {"type": "title", "text": "The Bleed Hole", "sub": "Cabin pressure mechanics"},
                      "gen": {"tool": "graphic"}}]
    tr["overlays"] = []
    tr["captions"] = {"enabled": False, "words": []}
    json.dump(t, open(out_json, "w"))
    if write_project:
        d = os.path.join(ROOT, "media", "projects", "hf-title-cmp")
        os.makedirs(d, exist_ok=True)
        json.dump(t, open(os.path.join(d, "timeline.json"), "w"))
    sys.path.insert(0, HERE)
    import hf_build as HB
    print("unsupported:", HB.unsupported(t))
    print("canvas", t["canvas"], "| visuals", len(tr["visuals"]), "| wrote", out_json)


def grab(video, t, path):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "%.3f" % t, "-i", video, "-frames:v", "1", path], check=True)


def compare(a, b, outdir):
    from PIL import Image, ImageChops, ImageStat
    os.makedirs(outdir, exist_ok=True)
    rows, worst = [], 0.0
    for t in TIMES:
        pa, pb = os.path.join(outdir, "r_%.1f.png" % t), os.path.join(outdir, "h_%.1f.png" % t)
        grab(a, t, pa)
        grab(b, t, pb)
        ia, ib = Image.open(pa).convert("RGB"), Image.open(pb).convert("RGB")
        if ib.size != ia.size:
            ib = ib.resize(ia.size)
        d = ImageChops.difference(ia, ib).convert("L")
        mean = ImageStat.Stat(d).mean[0]
        big = sum(d.histogram()[41:]) * 100.0 / (d.size[0] * d.size[1])
        worst = max(worst, mean)
        print("FRAME t=%.2f mean difference %.2f of 255, pixels differing a lot %.2f%%" % (t, mean, big))
        rows.append((ia, ib, d.point(lambda v: min(255, v * 4)).convert("RGB")))
    tw = 360 if rows[0][0].height > rows[0][0].width else 520
    def th(im):
        return im.resize((tw, int(im.height * tw / im.width)))
    hh = th(rows[0][0]).height
    sheet = Image.new("RGB", (tw * 3 + 20, (hh + 8) * len(rows)), (30, 30, 30))
    for r, trio in enumerate(rows):
        for k, im in enumerate(trio):
            sheet.paste(th(im), (k * (tw + 10), r * (hh + 8)))
    sheet.save(os.path.join(outdir, "sheet.png"))
    print("WORST mean difference %.2f | sheet: %s/sheet.png (Remotion | HyperFrames | difference x4)" % (worst, outdir))


if __name__ == "__main__":
    if sys.argv[1] == "make":
        make(sys.argv[2], sys.argv[3], sys.argv[4], len(sys.argv) > 5)
    else:
        compare(sys.argv[2], sys.argv[3], sys.argv[4])
