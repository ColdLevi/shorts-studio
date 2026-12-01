"""Voice first: synthesize every line, measure it, then derive scene timing from the audio.

Replaces fixed-slot timing (the cause of the dead-air pauses). Scenes are exactly as long
as their spoken line plus a short breath, so picture and voice stay locked.
"""
import asyncio
import math
import subprocess
from pathlib import Path

LEAD = 0.35      # silence before the first word
GAP = 0.28       # breath between lines (natural, not dead air)
TAIL = 0.70      # hold after the last word
PRE = 0.20       # a scene starts this long before its line, so the picture leads the voice
MIN_SCENE = 1.2  # seconds


def _dur(path):
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)])
    return float(out.decode().strip())


async def _synth(lines, voice, rate, outdir):
    import edge_tts
    for i, text in enumerate(lines):
        last = None
        for attempt in range(3):
            try:
                await edge_tts.Communicate(text, voice, rate=rate).save(str(outdir / f"raw{i}.mp3"))
                last = None
                break
            except Exception as e:  # network hiccup
                last = e
                await asyncio.sleep(3 * (attempt + 1))
        if last:
            raise RuntimeError(f"voice synthesis failed for line {i + 1}: {last!r}")


def _trim(raw, clip):
    """Cut leading and trailing silence, convert to 44.1 kHz mono wav."""
    trim = ("silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.04,"
            "areverse,"
            "silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.04,"
            "areverse")
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-af", trim,
                        "-ar", "44100", "-ac", "1", str(clip)])
    if r.returncode != 0 or not clip.exists() or _dur(clip) < 0.25:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw),
                        "-ar", "44100", "-ac", "1", str(clip)], check=True)


def build(lines, outdir, fps=30, voice="en-US-AndrewNeural", rate="+0%", width=1080, height=1920):
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    asyncio.run(_synth(lines, voice, rate, outdir))
    return assemble(lines, outdir, fps, width, height)


def assemble(lines, outdir, fps=30, width=1080, height=1920):
    """Trim clips, lay them on a timeline, write voice.wav, return the timings dict."""
    outdir = Path(outdir)
    clips = []
    for i in range(len(lines)):
        clip = outdir / f"clip{i}.wav"
        raw = outdir / f"raw{i}.mp3"
        if raw.exists():
            _trim(raw, clip)
        clips.append((clip, _dur(clip)))

    starts, t = [], LEAD
    for _, d in clips:
        starts.append(t)
        t += d + GAP
    end = starts[-1] + clips[-1][1] + TAIL
    total = math.ceil(end * fps)

    bounds = [0] + [max(1, round((s - PRE) * fps)) for s in starts[1:]] + [total]
    for i in range(1, len(bounds) - 1):
        bounds[i] = max(bounds[i], bounds[i - 1] + int(MIN_SCENE * fps))
        bounds[i] = min(bounds[i], total - int(MIN_SCENE * fps))

    scenes = []
    for i, (_, d) in enumerate(clips):
        b0, b1 = bounds[i], bounds[i + 1]
        scenes.append({
            "start": b0,
            "dur": b1 - b0,
            "speakFrom": max(0, round(starts[i] * fps) - b0),
            "speakFor": round(d * fps),
        })

    n = len(clips)
    inputs, filt = [], []
    for i, (clip, _) in enumerate(clips):
        inputs += ["-i", str(clip)]
        filt.append(f"[{i}:a]adelay={int(starts[i] * 1000)}:all=1[a{i}]")
    mix = ("".join(f"[a{i}]" for i in range(n)) +
           f"amix=inputs={n}:normalize=0:dropout_transition=0,"
           f"loudnorm=I=-14:TP=-1.5:LRA=11,apad=whole_dur={total / fps:.3f}[out]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs,
                    "-filter_complex", ";".join(filt + [mix]),
                    "-map", "[out]", "-t", f"{total / fps:.3f}", "-ar", "44100", "-ac", "1",
                    str(outdir / "voice.wav")], check=True)

    return {
        "fps": fps, "width": width, "height": height, "total": total,
        "scenes": scenes, "lines": lines,
        "speech_seconds": round(sum(d for _, d in clips), 2),
        "seconds": round(total / fps, 2),
    }
