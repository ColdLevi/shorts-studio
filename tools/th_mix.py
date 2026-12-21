import json, os, subprocess, sys

d, vid = sys.argv[1], sys.argv[2]
music = sys.argv[3] if len(sys.argv) > 3 else "none"
grain = sys.argv[4] if len(sys.argv) > 4 else "none"
out = d + "/final.mp4"
SFX = "media/library/sfx/clips/"
MUS = "media/library/music/clips/"
VF = {"light": "noise=alls=7:allf=t,vignette=angle=PI/5"}.get(grain, "")
VARGS = ["-vf", VF, "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p"] if VF else ["-c:v", "copy"]

def plain():
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vid] + VARGS + ["-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], check=True)

try:
    plan = json.load(open(d + "/sfx.json"))
except Exception:
    plan = []
plan = [p for p in plan if os.path.exists(SFX + p["file"])][:40]
mpath = MUS + music + ".mp3" if music and music != "none" else ""
if mpath and not os.path.exists(mpath):
    print("music not found:", mpath)
    mpath = ""
if not plan and not mpath:
    plain()
    print("MIX voice only grain=%s" % (grain if VF else "none"))
    sys.exit(0)

cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", vid]
for p in plan:
    cmd += ["-i", SFX + p["file"]]
if mpath:
    cmd += ["-stream_loop", "-1", "-i", mpath]
ST = "aresample=48000,aformat=channel_layouts=stereo"
fl = []
if mpath:
    fl.append("[0:a]" + ST + ",asplit=2[vo][sc]")
else:
    fl.append("[0:a]" + ST + "[vo]")
labels = ["[vo]"]
for i, p in enumerate(plan, start=1):
    ms = int(round(max(0.0, p["t"]) * 1000))
    fl.append("[%d:a]%s,volume=%.2f,adelay=%d:all=1[s%d]" % (i, ST, p["vol"], ms, i))
    labels.append("[s%d]" % i)
if mpath:
    mi = len(plan) + 1
    fl.append("[%d:a]%s,volume=0.30[mv]" % (mi, ST))
    fl.append("[mv][sc]sidechaincompress=threshold=0.03:ratio=10:attack=15:release=500[md]")
    labels.append("[md]")
fl.append("".join(labels) + "amix=inputs=%d:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[out]" % len(labels))
cmd += ["-filter_complex", ";".join(fl), "-map", "0:v", "-map", "[out]"] + VARGS + ["-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out]
try:
    subprocess.run(cmd, check=True)
    print("MIX sfx=%d music=%s grain=%s" % (len(plan), music if mpath else "none", grain if VF else "none"))
except subprocess.CalledProcessError:
    print("MIX FAILED, voice only")
    plain()
