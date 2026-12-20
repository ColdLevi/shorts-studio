import json, re, subprocess, sys
import numpy as np

d = sys.argv[1]
tp = d + "/transcript.json"
t = json.load(open(tp))
words = t["words"]
raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", d + "/tight.mp4", "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"])
a = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
sr = 16000
vals = []
for w in words:
    s = int(w["start"] * sr)
    e = max(s + 1, int(w["end"] * sr))
    seg = a[s:e]
    rms = float(np.sqrt(np.mean(seg * seg))) if len(seg) else 0.0
    vals.append(20.0 * np.log10(rms + 1e-6))
arr = np.array(vals) if vals else np.array([0.0])
mu = float(arr.mean())
sd = float(arr.std()) or 1.0
n = 0
for w, v in zip(words, vals):
    clean = re.sub(r"[^A-Za-z0-9%$]", "", w["w"])
    strong = len(clean) >= 4 or any(ch.isdigit() for ch in clean)
    w["emph"] = bool(strong and (v - mu) / sd >= 0.9)
    n += 1 if w["emph"] else 0
json.dump(t, open(tp, "w"), indent=1)
print("emphasis words: %d of %d" % (n, len(words)))
