"""Download the user's recording, transcribe it, cut it into one clip per line."""
import json, os, subprocess, sys, urllib.request
from pathlib import Path


def split_lines(words):
    groups, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        if not nxt or (len(cur) >= 3 and (w[0].rstrip('"').endswith((".", "?", "!")) or nxt[1] - w[2] > 0.7)):
            groups.append(cur)
            cur = []
    while len(groups) > 10:
        i = min(range(len(groups) - 1), key=lambda k: len(groups[k]) + len(groups[k + 1]))
        groups[i:i + 2] = [groups[i] + groups[i + 1]]
    while len(groups) < 3:
        i = max(range(len(groups)), key=lambda k: len(groups[k]))
        g = groups[i]
        if len(g) < 2:
            raise SystemExit("recording too short: say at least a few words")
        groups[i:i + 1] = [g[:len(g) // 2], g[len(g) // 2:]]
    return groups


def main():
    from faster_whisper import WhisperModel
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    token = os.environ["TELEGRAM_TOKEN"]
    try:
        url = f"https://api.telegram.org/bot{token}/getFile?file_id={os.environ['FILE_ID']}"
        path = json.load(urllib.request.urlopen(url, timeout=60))["result"]["file_path"]
        src = out / "source"
        urllib.request.urlretrieve(f"https://api.telegram.org/file/bot{token}/{path}", src)
    except Exception as e:
        raise SystemExit("could not download the voice-over: " + type(e).__name__)
    segs, _ = WhisperModel("small", compute_type="int8").transcribe(str(src), word_timestamps=True)
    words = [(w.word.strip(), w.start, w.end) for s in segs for w in (s.words or []) if w.word.strip()]
    if not words:
        raise SystemExit("no speech found in the voice-over")
    groups = split_lines(words)
    cuts = [max(0.0, groups[0][0][1] - 0.15)]
    cuts += [(a[-1][2] + b[0][1]) / 2 for a, b in zip(groups, groups[1:])]
    cuts.append(groups[-1][-1][2] + 0.3)
    for i in range(len(groups)):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-ss", f"{cuts[i]:.3f}",
                        "-to", f"{cuts[i + 1]:.3f}", "-vn", str(out / f"raw{i}.mp3")], check=True)
    lines = [" ".join(w[0] for w in g) for g in groups]
    (out / "lines.json").write_text(json.dumps(lines))
    print("voice-over lines:", json.dumps(lines))


if __name__ == "__main__":
    main()
