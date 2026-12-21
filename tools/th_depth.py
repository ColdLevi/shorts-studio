import json, os, re, subprocess, sys

d, pub = sys.argv[1], sys.argv[2]
pp = d + "/props.json"
props = json.load(open(pp))
props["depth"] = []
fps = int(props["fps"])
dur = float(props["duration"])
fx = props.get("fx") or []

def save():
    json.dump(props, open(pp, "w"))

cands = []
for w in props["words"]:
    clean = re.sub(r"[^A-Za-z]", "", w["w"])
    if not w.get("emph") or len(clean) < 4 or len(clean) > 12:
        continue
    if re.search(r"\d", w["w"]) or w["start"] < 2.0:
        continue
    t0 = max(0.0, w["start"] - 0.15)
    t1 = min(dur - 0.1, max(w["end"] + 0.9, t0 + 1.4))
    if t1 - t0 > 2.2:
        t1 = t0 + 2.2
    if t1 - t0 < 1.0:
        continue
    if any(t0 - 0.15 <= e["t"] <= t1 + 0.15 for e in fx):
        continue
    cands.append({"t0": t0, "t1": t1, "text": clean.upper()})
cands.sort(key=lambda c: -len(c["text"]))
picked = []
for c in cands:
    if len(picked) >= 2:
        break
    if all(abs(c["t0"] - p["t0"]) >= 14.0 for p in picked):
        picked.append(c)
picked.sort(key=lambda c: c["t0"])
print("depth candidates=%d picked=%d" % (len(cands), len(picked)))
if not picked:
    save()
    sys.exit(0)

try:
    from PIL import Image
    from rembg import remove, new_session
    try:
        sess = new_session("u2net_human_seg")
    except Exception as e:
        print("human seg model unavailable, using u2netp:", repr(e))
        sess = new_session("u2netp")
    cutdir = pub + "/th/cut"
    os.makedirs(cutdir, exist_ok=True)
    for c in picked:
        sf = int(round(c["t0"] * fps))
        n = int(round((c["t1"] - c["t0"]) * fps))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "%.3f" % c["t0"], "-i", d + "/tight.mp4", "-frames:v", str(n), "-vf", "fps=%d" % fps, "-start_number", str(sf), cutdir + "/f_%05d.png"], check=True)
        got = 0
        while got < n and os.path.exists("%s/f_%05d.png" % (cutdir, sf + got)):
            got += 1
        n = got
        if n < fps:
            print("window %s skipped: only %d frames extracted" % (c["text"], n))
            continue
        covs = []
        for i in range(n):
            fp = "%s/f_%05d.png" % (cutdir, sf + i)
            im = Image.open(fp).convert("RGB")
            m = remove(im, session=sess, only_mask=True)
            h = m.histogram()
            covs.append(sum(h[128:]) / float(m.width * m.height))
            im.putalpha(m)
            im.save(fp)
        covs.sort()
        med = covs[len(covs) // 2]
        print("window %.2f-%.2fs %s frames=%d coverage=%.2f" % (c["t0"], c["t1"], c["text"], n, med))
        if 0.05 <= med <= 0.85:
            props["depth"].append({"start": round(c["t0"], 3), "end": round(c["t1"], 3), "startFrame": sf, "frames": n, "text": c["text"]})
        else:
            print("  skipped: cutout coverage out of range")
except Exception as e:
    print("depth cutouts failed, continuing without them:", repr(e))
    props["depth"] = []
save()
print("depth windows=%d" % len(props["depth"]))
