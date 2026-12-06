import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hf_title as HT
CFG = {"title": (11, 200), "sub": (16, 100), "heading": (18, 100), "counter": (9, 180)}
data = json.load(open(sys.argv[1]))
bad = 0
for key, vals in sorted(data.items()):
    name, fps = key.split("@")
    d, s = CFG[name]
    worst = max(abs(HT.spring(f, int(fps), d, s) - v) for f, v in enumerate(vals))
    ok = worst <= 0.003
    bad += 0 if ok else 1
    print(("PASS  " if ok else "FAIL  ") + key + " max difference %.5f" % worst)
print("SUMMARY: %d of %d configs match" % (len(data) - bad, len(data)))
sys.exit(1 if bad else 0)
