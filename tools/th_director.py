import json, sys

d = sys.argv[1]
SCALE, MIN_HOLD, HOLD_MIN, BIG_GAP, SFX_GAP = 1.10, 3.0, 1.4, 4.0, 1.5
words = json.load(open(d + "/transcript.json"))["words"]
cuts = json.load(open(d + "/cuts.json"))

items = []
for i, c in enumerate(cuts):
    if i > 0:
        items.append((c["out_start"], "cut"))
for w in words:
    if w.get("emph"):
        items.append((max(0.0, w["start"] - 0.05), "emph"))
    if w["w"] and w["w"][-1] in ".!?":
        items.append((w["end"] + 0.08, "end"))
items.sort(key=lambda x: x[0])

zoom, level, last = [], 1.0, -99.0
for t, kind in items:
    if kind == "cut":
        if t - last >= MIN_HOLD:
            level = SCALE if level == 1.0 else 1.0
            zoom.append({"t": round(t, 3), "level": level, "snap": True})
            last = t
    elif kind == "emph":
        if level == 1.0 and t - last >= MIN_HOLD:
            level = SCALE
            zoom.append({"t": round(t, 3), "level": level, "snap": False})
            last = t
    else:
        if level > 1.0 and t - last >= HOLD_MIN:
            level = 1.0
            zoom.append({"t": round(t, 3), "level": level, "snap": False})
            last = t

fx, lastbig, n, direction = [], -99.0, 0, 1
kinds = ["whip", "flash", "whip"]
for c in cuts[1:]:
    ct = c["out_start"]
    if ct - lastbig >= BIG_GAP:
        k = kinds[n % 3]
        if k == "whip":
            fx.append({"t": round(ct, 3), "type": "whip", "dir": direction})
            direction = -direction
        else:
            fx.append({"t": round(ct, 3), "type": "flash", "dir": 0})
        lastbig = ct
        n += 1

cand = []
whoosh = ["whoosh-soft.mp3", "whoosh-wind.mp3"]
wi = 0
for e in fx:
    if e["type"] == "whip":
        cand.append({"t": max(0.0, e["t"] - 0.08), "file": whoosh[wi % 2], "vol": 0.5, "prio": 3})
        wi += 1
    else:
        cand.append({"t": max(0.0, e["t"] - 0.02), "file": "impact-deep-soft.mp3", "vol": 0.5, "prio": 4})
for z in zoom:
    if not z["snap"] and z["level"] > 1.0:
        cand.append({"t": z["t"], "file": "impact-soft.mp3", "vol": 0.4, "prio": 2})
cand.sort(key=lambda c: (-c["prio"], c["t"]))
kept = []
for c in cand:
    if all(abs(c["t"] - k["t"]) >= SFX_GAP for k in kept):
        kept.append(c)
kept.sort(key=lambda c: c["t"])
sfx = [{"t": round(c["t"], 3), "file": c["file"], "vol": c["vol"]} for c in kept]

pp = d + "/props.json"
props = json.load(open(pp))
props["zoomEvents"] = zoom
props["fx"] = fx
json.dump(props, open(pp, "w"))
json.dump(sfx, open(d + "/sfx.json", "w"), indent=1)
print("director zooms=%d transitions=%d (whip=%d flash=%d) sfx=%d" % (len(zoom), len(fx), sum(1 for e in fx if e["type"] == "whip"), sum(1 for e in fx if e["type"] == "flash"), len(sfx)))
