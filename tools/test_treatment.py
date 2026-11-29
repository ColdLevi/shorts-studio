#!/usr/bin/env python3
import json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import treatment as TR

BEATS = [
    {"narration": "Every rocket launch looks like it goes straight up. It does not."},
    {"narration": "Within seconds the rocket starts leaning over, sideways, toward the horizon."},
    {"narration": "Going up is the easy part. Staying up is the hard part."},
    {"narration": "To stay in orbit you need to be moving sideways at about twenty-eight thousand kilometres an hour."},
    {"narration": "So the rocket spends most of its fuel going sideways, not up."},
    {"narration": "That curve is called the gravity turn, and it saves enormous amounts of fuel."},
    {"narration": "Watch the next launch closely and you will see the tilt happen within the first minute."},
    {"narration": "Rockets do not fly to space. They fly sideways until the ground falls away."},
]
SPEC = {"topic": "why rockets never fly straight up", "title": "Why Rockets Never Fly Straight Up",
        "style": "documentary, warm paper, clean diagrams"}
FRAMINGS = ["wide", "full", "medium", "close", "insert"]
CAMERAS = ["push", "pull", "pan", "track", "crane", "zoom", "hold"]
R = []


def check(name, ok, note=""):
    R.append(ok)
    print(("PASS  " if ok else "FAIL  ") + name + ((" - " + note) if note else ""))


def has_any(text, words):
    t = str(text).lower()
    return [w for w in words if w in t]


# 1. off by default
os.environ.pop("STUDIO_TREATMENT", None)
check("1 off by default returns nothing", TR.make(SPEC, BEATS) is None)

# 2. on but no key: skips, never crashes
os.environ["STUDIO_TREATMENT"] = "on"
key = os.environ.pop("GEMINI_API_KEY", "")
try:
    check("2 no key skips cleanly", TR.make(SPEC, BEATS) is None)
except Exception as e:
    check("2 no key skips cleanly", False, "raised " + str(e)[:80])

# 3. live call
if not key:
    print("SKIP  3 live call (no GEMINI_API_KEY in this environment)")
else:
    os.environ["GEMINI_API_KEY"] = key
    d = None
    try:
        d = TR.make(SPEC, BEATS)
    except Exception as e:
        print("live call raised:", str(e)[:120])
    check("3a live call returned a treatment", isinstance(d, dict))
    if isinstance(d, dict):
        st = d.get("structures") or []
        outs = [str(s.get("outline", "")).strip() for s in st if isinstance(s, dict)]
        check("3b three different structures", len(st) == 3 and len(set(outs)) == 3, str(len(st)) + " found")
        names = [str(s.get("name", "")).strip().lower() for s in st if isinstance(s, dict)]
        ch = str(d.get("chosen", "")).strip().lower()
        check("3c chosen matches a structure", bool(ch) and any(n and (n in ch or ch in n) for n in names), ch[:40])
        check("3d has a reason and a logline", bool(str(d.get("why", "")).strip()) and bool(str(d.get("logline", "")).strip()))
        shots = d.get("shots") or []
        try:
            idx = sorted(int(s.get("i")) for s in shots)
        except Exception:
            idx = []
        check("3e a shot for every beat", idx == list(range(1, len(BEATS) + 1)), str(idx))
        fr = [has_any(s.get("framing", ""), FRAMINGS) for s in shots]
        check("3f every framing is valid", bool(fr) and all(fr))
        cams = set(c for s in shots for c in has_any(s.get("camera", ""), CAMERAS))
        check("3g at least 4 different camera moves", len(cams) >= 4, ", ".join(sorted(cams)))
        check("3h every shot has a reason", bool(shots) and all(str(s.get("why", "")).strip() for s in shots))
        sil = d.get("silences") or []
        try:
            okpos = all(1 <= int(x.get("before_beat")) <= len(BEATS) for x in sil)
        except Exception:
            okpos = False
        check("3i at least 2 silences on real beats", len(sil) >= 2 and okpos, str(len(sil)) + " found")
        tmp = tempfile.mkdtemp()
        p = os.path.join(tmp, "treatment.json")
        json.dump(d, open(p, "w"), indent=1, ensure_ascii=False)
        check("4 saves and reloads intact", json.load(open(p)) == d)
        print("\n----- TREATMENT (read this, is it good?) -----")
        print("LOGLINE:", d.get("logline"))
        for s in st:
            print("STRUCTURE:", s.get("name"), "-", str(s.get("outline", ""))[:160])
        print("CHOSEN:", d.get("chosen"), "-", str(d.get("why", ""))[:200])
        for s in shots:
            print("SHOT", s.get("i"), s.get("framing"), "/", s.get("camera"), "-", str(s.get("why", ""))[:110])
        for x in sil:
            print("SILENCE before beat", x.get("before_beat"), "-", str(x.get("why", ""))[:100])

print("\nSUMMARY: %d passed, %d failed" % (sum(R), len(R) - sum(R)))
sys.exit(0 if all(R) else 1)
