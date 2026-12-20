import argparse, json, os, re, subprocess, sys
from faster_whisper import WhisperModel

FILLERS = {"um", "uh", "uhm", "umm", "er", "erm", "hmm", "mm"}

def run(cmd):
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)

def duration(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", path])
    return float(out.decode().strip())

def norm(w):
    return re.sub(r"[^a-z]", "", w.lower())

ap = argparse.ArgumentParser()
ap.add_argument("video")
ap.add_argument("outdir")
ap.add_argument("--model", default="base")
ap.add_argument("--pad", type=float, default=0.08)
ap.add_argument("--gap", type=float, default=0.45)
ap.add_argument("--prompt", default="Umm, uh, so, like, you know, I mean, hmm. Okay, so, um, let me, uh, start again.")
a = ap.parse_args()

os.makedirs(a.outdir, exist_ok=True)
wav = os.path.join(a.outdir, "audio.wav")
run(["ffmpeg", "-y", "-loglevel", "error", "-i", a.video, "-vn", "-ac", "1", "-ar", "16000", wav])
total = duration(a.video)

model = WhisperModel(a.model, device="cpu", compute_type="int8")
segs, info = model.transcribe(wav, word_timestamps=True, initial_prompt=a.prompt)
words = []
for s in segs:
    for w in (s.words or []):
        words.append({"w": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)})
print("language:", info.language, "words:", len(words), flush=True)
if not words:
    print("NO WORDS FOUND")
    sys.exit(1)

groups, cur, prev, filler_between = [], [], None, False
for w in words:
    if norm(w["w"]) in FILLERS:
        w["filler"] = True
        if prev is not None:
            filler_between = True
        continue
    w["filler"] = False
    if prev is not None and (w["start"] - prev["end"] > a.gap or filler_between):
        groups.append(cur)
        cur = []
    cur.append(w)
    prev = w
    filler_between = False
if cur:
    groups.append(cur)
if not groups:
    print("ONLY FILLERS FOUND")
    sys.exit(1)

spans = []
for g in groups:
    s = max(0.0, g[0]["start"] - a.pad)
    e = min(total, g[-1]["end"] + a.pad)
    if spans and s <= spans[-1][1]:
        spans[-1][1] = max(spans[-1][1], e)
    else:
        spans.append([s, e])

parts = []
for i, (s, e) in enumerate(spans):
    parts.append("[0:v]trim=start=%.3f:end=%.3f,setpts=PTS-STARTPTS[v%d];[0:a]atrim=start=%.3f:end=%.3f,asetpts=PTS-STARTPTS[a%d]" % (s, e, i, s, e, i))
n = len(spans)
parts.append("".join("[v%d][a%d]" % (i, i) for i in range(n)) + "concat=n=%d:v=1:a=1[v][a]" % n)
fgpath = os.path.join(a.outdir, "filter.txt")
with open(fgpath, "w") as f:
    f.write(";\n".join(parts))

out = os.path.join(a.outdir, "tight.mp4")
run(["ffmpeg", "-y", "-loglevel", "error", "-i", a.video, "-filter_complex_script", fgpath,
     "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
     "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out])

off, cuts, new_words = 0.0, [], []
for (s, e) in spans:
    cuts.append({"src_start": round(s, 3), "src_end": round(e, 3), "out_start": round(off, 3), "out_end": round(off + e - s, 3)})
    for w in words:
        if not w["filler"] and w["start"] >= s - 1e-6 and w["end"] <= e + 1e-6:
            new_words.append({"w": w["w"], "start": round(off + w["start"] - s, 3), "end": round(off + w["end"] - s, 3)})
    off += e - s

with open(os.path.join(a.outdir, "cuts.json"), "w") as f:
    json.dump(cuts, f, indent=1)
with open(os.path.join(a.outdir, "transcript.json"), "w") as f:
    json.dump({"language": info.language, "words": new_words, "source_words": words}, f, indent=1)

fillers = sum(1 for w in words if w["filler"])
print("SUMMARY original=%.1fs tight=%.1fs removed=%.1fs segments=%d fillers_removed=%d" % (total, off, total - off, n, fillers))
