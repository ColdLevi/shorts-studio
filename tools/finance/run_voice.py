"""Voice-first finance video: your own voice-over goes in, the video is built around it (each scene lasts as long as you speak it).
Env: FIN_AUDIO (voice-over file), FIN_TOPIC (optional), FIN_STYLE (auto|retro|mixed), FIN_WHISPER (tiny|base|small, default small).
The existing /finance flow (run.py) is not touched."""
import difflib, json, os, pathlib, re, subprocess, sys

def log(*a): print(*a, flush=True)

def norm(w): return re.sub(r"[^a-z0-9]", "", str(w).lower())

def probe_dur(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)])
    return float(out.decode().strip())

def prep_audio(src, dst):
    """Trim silence at both ends, cut low rumble, level to -14 LUFS, stereo wav."""
    flt = ("highpass=f=80,"
           "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.1,"
           "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.2,areverse,"
           "loudnorm=I=-14:TP=-1.5:LRA=11")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-vn", "-ac", "2", "-ar", "44100", "-af", flt, str(dst)], check=True)

def transcribe(wav, model_name):
    from faster_whisper import WhisperModel
    m = WhisperModel(model_name, device="cpu", compute_type="int8")
    import numpy as np
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(wav), "-f", "f32le", "-ac", "1", "-ar", "16000", "-"])
    audio = np.frombuffer(raw, dtype=np.float32)
    segs, info = m.transcribe(audio, word_timestamps=True)
    words = []
    for s in segs:
        for w in (s.words or []):
            t = w.word.strip()
            if t: words.append({"w": t, "start": float(w.start), "end": float(w.end)})
    return words, info.language

def merge_tokens(words):
    """Whisper splits 'multi-billionaires' into two tokens; glue the pieces back."""
    out = []
    for w in words:
        if out and re.match(r"^[-'\u2019]", w["w"]):
            out[-1]["w"] += w["w"]; out[-1]["end"] = w["end"]
        else:
            out.append(dict(w))
    return out

def align_tokens(S, T):
    """S: script tokens (normalised). T: spoken words [{'n','start','end'}].
    Returns ([(start, end)] for every script token, share of tokens that matched the speech)."""
    tn = [t["n"] for t in T]
    sm = difflib.SequenceMatcher(None, S, tn, autojunk=False)
    mapi = {}
    for a, b, size in sm.get_matching_blocks():
        for k in range(size): mapi[a + k] = b + k
    n = len(S)
    times = [None] * n
    for i, j in mapi.items(): times[i] = (T[j]["start"], T[j]["end"])
    total_end = T[-1]["end"] if T else 0.0
    i = 0
    while i < n:
        if times[i] is not None: i += 1; continue
        j = i
        while j < n and times[j] is None: j += 1
        t0 = times[i - 1][1] if i > 0 else 0.0
        t1 = times[j][0] if j < n else total_end
        if t1 < t0: t1 = t0
        k = j - i
        for m in range(k):
            times[i + m] = (t0 + (t1 - t0) * m / k, t0 + (t1 - t0) * (m + 1) / k)
        i = j
    return times, (len(mapi) / n if n else 0.0)

def align_assign(spec, T, min_ratio=0.6):
    """Match the spec's caption lines to the spoken words. Returns ([(segment_index, [(start, end, text)])], match ratio) or (None, ratio)."""
    segs = spec["segments"]
    S, owner, texts = [], [], {}
    for si, seg in enumerate(segs):
        for ci, cap in enumerate(seg.get("captions") or []):
            texts[(si, ci)] = str(cap[2])
            for w in str(cap[2]).split():
                n = norm(w)
                if n: S.append(n); owner.append((si, ci))
    if not S or not T: return None, 0.0
    times, ratio = align_tokens(S, T)
    if ratio < min_ratio: return None, ratio
    span = {}
    for k, key in enumerate(owner):
        a, b = times[k]
        span[key] = (min(span[key][0], a), max(span[key][1], b)) if key in span else (a, b)
    by_seg = {}
    for (si, ci), (a, b) in span.items(): by_seg.setdefault(si, []).append((ci, a, b))
    assigned = []
    for si in sorted(by_seg):
        assigned.append((si, [(a, b, texts[(si, ci)]) for ci, a, b in sorted(by_seg[si])]))
    return assigned, ratio

def make_lines(words, max_chars=62, gap=0.35):
    lines, cur = [], []
    for w in words:
        if cur:
            text = " ".join(x["w"] for x in cur)
            if len(text) + 1 + len(w["w"]) > max_chars or w["start"] - cur[-1]["end"] > gap or re.search(r"[.!?]$", cur[-1]["w"]):
                lines.append(cur); cur = []
        cur.append(w)
    if cur: lines.append(cur)
    merged = []
    for l in lines:      # no one-or-two-word orphan lines: glue them to the line before
        if merged and len(l) <= 2 and len(" ".join(x["w"] for x in merged[-1] + l)) <= max_chars + 14:
            merged[-1] = merged[-1] + l
        else:
            merged.append(l)
    return [{"text": " ".join(x["w"] for x in l), "start": l[0]["start"], "end": l[-1]["end"]} for l in merged]

def fallback_assign(spec, words):
    """The written scenes did not match what was said: keep the scenes, but caption and time them from your real words."""
    lines = make_lines(words)
    segs = spec["segments"]
    K = min(len(segs), len(lines))
    if K == 0: return []
    wts = [max(1, len(segs[i].get("captions") or [])) for i in range(K)]
    L, total, used, acc, assigned = len(lines), sum(wts), 0, 0.0, []
    for i in range(K):
        acc += wts[i] * L / total
        target = L if i == K - 1 else int(round(acc))
        c = max(1, target - used)
        c = min(c, L - used - (K - 1 - i))
        chunk = lines[used:used + c]; used += c
        assigned.append((i, [(l["start"], l["end"], l["text"]) for l in chunk]))
    return assigned

def build(spec, assigned, audio_end, tail=0.35):
    """Scene lengths and caption times come from the speech. Scenes tile the audio with no gaps."""
    segs = spec["segments"]
    starts = []
    for idx, (si, caps) in enumerate(assigned):
        starts.append(0.0 if idx == 0 else max(starts[-1] + 1.0, caps[0][0]))
    out = []
    for idx, (si, caps) in enumerate(assigned):
        s0 = starts[idx]
        e0 = starts[idx + 1] if idx + 1 < len(assigned) else max(audio_end + tail, s0 + 1.0)
        dur = e0 - s0
        rel = []
        for pos, (a, b, text) in enumerate(caps):
            ta = max(0.0, a - s0)
            if rel and ta < rel[-1][0] + 0.3: ta = rel[-1][0] + 0.3
            ta = min(ta, max(0.0, dur - 0.3))
            tb = min(dur - 0.02, max(b - s0 + 0.2, ta + 0.3))
            if pos + 1 < len(caps):
                nxt = max(0.0, caps[pos + 1][0] - s0)
                tb = min(tb, max(ta + 0.25, nxt - 0.02))
            rel.append((round(ta, 3), round(max(tb, ta + 0.1), 3), text))
        seg = dict(segs[si]); seg["dur"] = round(dur, 3); seg["captions"] = rel
        out.append(seg)
    last = assigned[-1][0]
    for si in range(last + 1, len(segs)):      # an end card with no narration keeps a short hold after the voice
        seg = dict(segs[si]); seg["dur"] = round(min(float(seg.get("dur") or 2.0), 3.0), 3); out.append(seg)
    spec2 = dict(spec); spec2["segments"] = out
    return spec2, round(sum(s["dur"] for s in out), 3)

def main():
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    from fvb import backends, proxyllm, narrate
    from fvb.engine import normalize_spec
    OUT = pathlib.Path("fin-out"); OUT.mkdir(exist_ok=True)
    src = os.environ.get("FIN_AUDIO", "").strip()
    if not src or not os.path.exists(src): sys.exit("no voice-over file found: " + repr(src))
    wav = OUT / "voice.wav"
    prep_audio(src, wav)
    audio_end = probe_dur(wav)
    log("voice-over: %.1fs after cleanup" % audio_end)
    words, lang = transcribe(wav, os.environ.get("FIN_WHISPER", "small") or "small")
    words = merge_tokens(words)
    log("heard %d words (language %s)" % (len(words), lang))
    if len(words) < 8: sys.exit("could not hear enough speech in the voice-over")
    script = " ".join(w["w"] for w in words)
    topic = os.environ.get("FIN_TOPIC", "").strip() or script[:100]
    style = os.environ.get("FIN_STYLE", "").strip().lower() or None
    ask = (topic + "\n\nThe narrator has ALREADY recorded this voice-over. Use these exact words, in this order, as the captions. "
           "Build one scene per idea and do not add, drop or reword anything:\n" + script[:1800])
    log("writing the spec with the proxy...")
    spec = normalize_spec(proxyllm.make_spec(ask, style=style))
    T = [dict(w, n=norm(w["w"])) for w in words if norm(w["w"])]
    assigned, ratio = align_assign(spec, T)
    mode = "aligned"
    if not assigned:
        mode = "fallback"
        log("WARNING: the written scenes matched only %.0f%% of what you said, so the scenes are kept but captions and timing follow your words" % (ratio * 100))
        assigned = fallback_assign(spec, words)
    if not assigned: sys.exit("could not place any caption lines")
    log("mode: %s, word match %.0f%%" % (mode, ratio * 100))
    spec2, total = build(spec, assigned, audio_end)
    padded = OUT / "voice_pad.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-af", "apad=whole_dur=%.3f" % total, "-t", "%.3f" % total, str(padded)], check=True)
    (OUT / "spec.json").write_text(json.dumps(spec2, indent=1, default=list))
    log("segments:", [(s["type"], s["dur"]) for s in spec2["segments"]], "total", total, "s")
    last = [-1]
    def prog(f):
        p = int(f * 10)
        if p != last[0]: last[0] = p; log("render %d%%" % (p * 10))
    backends.render(spec2, str(OUT / "video.mp4"), "pil", 24, prog)
    vd = probe_dur(OUT / "video.mp4")
    log("video %.2fs, planned %.2fs" % (vd, total))
    if abs(vd - total) > 1.0: sys.exit("TIMING MISMATCH: the renderer did not keep the scene lengths (video %.1fs, planned %.1fs)" % (vd, total))
    narrate.mux(OUT / "video.mp4", padded, OUT / "final.mp4")
    (OUT / "caption.txt").write_text((spec2.get("title") or topic or "Finance explainer")[:200])
    (OUT / "summary.json").write_text(json.dumps({"mode": mode, "match": round(ratio, 2), "voice_seconds": round(audio_end, 1), "video_seconds": round(total, 1), "words": len(words), "segments": [s["type"] for s in spec2["segments"]]}))
    log("done", (OUT / "final.mp4").stat().st_size, "bytes")

if __name__ == "__main__":
    main()
