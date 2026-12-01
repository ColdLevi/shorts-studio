#!/usr/bin/env python3
"""Probe: render each graphic/scene clip of a project in Remotion as its own short segment. Report only.
  hf_probe.py make <project_id> <outdir> | list <outdir> | report <outdir>"""
import json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def make(pid, outdir):
    t = json.load(open(os.path.join(ROOT, "media", "projects", pid, "timeline.json")))
    fps = int((t.get("canvas") or {}).get("fps") or 30)
    vis = sorted(t["tracks"]["visuals"], key=lambda c: c["start"])
    total = max([t.get("duration") or 0] + [c["end"] for c in vis])
    os.makedirs(outdir, exist_ok=True)
    base = json.loads(json.dumps(t))
    tr = base["tracks"]
    for k in ("layers", "overlays", "voice", "music", "sfx"):
        tr[k] = []
    tr["captions"] = {"enabled": False, "words": []}
    tr["visuals"] = vis
    for c in vis:
        c["transition"] = {"type": "cut", "duration": 0}
    st = base.setdefault("style", {})
    st["vignette"] = False
    st["gfx"] = {"off": True}
    st["fx"] = {"flicker": False, "hold": 0, "jitter": 0, "letterbox": 0, "texture": "none"}
    st["title"] = {"show": False}
    json.dump(base, open(os.path.join(outdir, "probe.json"), "w"))
    clips = []
    for i, c in enumerate(vis):
        if c.get("kind") not in ("graphic", "scene"):
            continue
        end = c.get("end") or (vis[i + 1]["start"] if i + 1 < len(vis) else total)
        a = int(round(c["start"] * fps))
        b = max(a + 1, int(round(end * fps))) - 1
        clips.append({"id": c["id"], "type": (c.get("graphic") or {}).get("type") or c.get("kind"),
                      "start_f": a, "end_f": b, "seconds": round(end - c["start"], 2)})
    json.dump({"project": pid, "fps": fps, "clips": clips}, open(os.path.join(outdir, "manifest.json"), "w"), indent=1)
    print("probe timeline for", pid, "|", len(clips), "clips to render as segments")
    for m in clips:
        print(" ", m["id"], m["type"], "frames", m["start_f"], "-", m["end_f"], "(%.2fs)" % m["seconds"])


def lst(outdir):
    for m in json.load(open(os.path.join(outdir, "manifest.json")))["clips"]:
        print(m["id"], m["start_f"], m["end_f"])


def run(*a):
    return subprocess.run(a, capture_output=True, text=True)


def report(outdir):
    from PIL import Image
    man = json.load(open(os.path.join(outdir, "manifest.json")))
    rows = []
    for m in man["clips"]:
        p = os.path.join(outdir, "seg_%s.mp4" % m["id"])
        if not os.path.exists(p):
            print("SEG %s %s MISSING" % (m["id"], m["type"]))
            continue
        j = json.loads(run("ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height", "-of", "json", p).stdout or "{}")
        dur = float((j.get("format") or {}).get("duration") or 0)
        sts = j.get("streams") or []
        vs = [s for s in sts if s.get("codec_type") == "video"]
        has_a = any(s.get("codec_type") == "audio" for s in sts)
        wh = "%sx%s" % (vs[0].get("width"), vs[0].get("height")) if vs else "?"
        mean = "none"
        if has_a:
            r = run("ffmpeg", "-hide_banner", "-i", p, "-af", "volumedetect", "-vn", "-f", "null", "-")
            mm = re.search(r"mean_volume: (-?[\d.]+) dB", r.stderr)
            mean = (mm.group(1) + " dB") if mm else "?"
        print("SEG %s %s | %.2fs (clip %.2fs) | %s | audio %s, mean %s" % (m["id"], m["type"], dur, m["seconds"], wh, "yes" if has_a else "NO", mean))
        ims = []
        for k, tt in enumerate((0.25, dur / 2, max(0.1, dur - 0.15))):
            fp = os.path.join(outdir, "f_%s_%d.png" % (m["id"], k))
            run("ffmpeg", "-y", "-loglevel", "error", "-ss", "%.3f" % tt, "-i", p, "-frames:v", "1", fp)
            if os.path.exists(fp):
                ims.append(Image.open(fp).convert("RGB"))
        if ims:
            rows.append(ims)
    if rows:
        tw = 400 if rows[0][0].width >= rows[0][0].height else 220
        def th(im):
            return im.resize((tw, int(im.height * tw / im.width)))
        hh = th(rows[0][0]).height
        sheet = Image.new("RGB", (tw * 3 + 20, (hh + 6) * len(rows)), (30, 30, 30))
        for r, ims in enumerate(rows):
            for k, im in enumerate(ims):
                sheet.paste(th(im), (k * (tw + 10), r * (hh + 6)))
        sheet.save(os.path.join(outdir, "sheet.png"))
        print("sheet:", os.path.join(outdir, "sheet.png"))


if __name__ == "__main__":
    {"make": lambda: make(sys.argv[2], sys.argv[3]), "list": lambda: lst(sys.argv[2]), "report": lambda: report(sys.argv[2])}[sys.argv[1]]()
