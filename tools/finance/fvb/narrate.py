"""Voice-over for a spec. The caption lines ARE the script. Speech decides the caption timing (so words and picture stay together),
speed is nudged up to 1.35x when a segment has too many words, and everything is mixed into one loudness-normalised track."""
import pathlib, subprocess
from .engine import normalize_spec, _ffmpeg
from . import voice

GAP, TAIL, MAX_SPEED, LEAD = 0.15, 0.12, 1.35, 0.25

def narrate(spec, workdir, out_audio, log=print):
    """Returns (spec with retimed captions, stats). Raises if no line could be voiced."""
    spec = normalize_spec(spec); wd = pathlib.Path(workdir); wd.mkdir(parents=True, exist_ok=True)
    clips, offset, engines, squeezed = [], 0.0, set(), []
    for si, seg in enumerate(spec['segments']):
        D, caps = seg['dur'], seg['captions']
        raw = []
        for li, (a, b, txt) in enumerate(caps):
            p = wd / f's{si}_{li}.mp3'
            engines.add(voice.synth(txt, p)); raw.append((txt, p, voice.duration(p)))
        if raw:
            # each line keeps its planned start (so words stay in step with the picture) and only slides later when the line before is still being spoken
            plan = [min(max(LEAD, c[0]), D - 0.5) for c in caps]
            def place(speed):
                t, out = 0.0, []
                for (txt, p, d), a0 in zip(raw, plan):
                    t = max(t, a0); out.append((t, t + d / speed)); t = t + d / speed + GAP
                return out
            speed = 1.0
            while speed < MAX_SPEED - 1e-9 and place(speed)[-1][1] > D - TAIL: speed = round(speed + 0.05, 2)
            spots = place(speed)
            if spots[-1][1] > D - TAIL + 0.05: squeezed.append((si, round(spots[-1][1] - (D - TAIL), 2)))
            new = []
            for (txt, p, d), (t0, t1) in zip(raw, spots):
                end = min(t1, D - 0.05)
                new.append((round(t0, 3), round(max(end, t0 + 0.25), 3), txt))
                clips.append((offset + t0, p, speed, max(0.25, end - t0)))
            seg['captions'] = new
            log(f'  voice seg {si} ({seg["type"]}): {len(raw)} lines, speed x{speed:.2f}, first at {new[0][0]}s')
        offset += D
    if not clips: raise RuntimeError('no caption lines to voice')
    total = offset
    cmd, flt = [_ffmpeg(), '-y', '-loglevel', 'error'], []
    for _, p, _, _ in clips: cmd += ['-i', str(p)]
    for i, (st, _, speed, allowed) in enumerate(clips):
        f = [f'atempo={speed:.4f}'] if speed > 1.001 else []
        f += [f'atrim=0:{allowed:.3f}', 'asetpts=PTS-STARTPTS']
        if allowed > 0.4: f.append(f'afade=t=out:st={allowed - 0.12:.3f}:d=0.12')
        ms = int(st * 1000); f.append(f'adelay={ms}|{ms}')
        flt.append(f'[{i}:a]' + ','.join(f) + f'[a{i}]')
    flt.append(''.join(f'[a{i}]' for i in range(len(clips))) + f'amix=inputs={len(clips)}:normalize=0:duration=longest,loudnorm=I=-16:TP=-1.5:LRA=11,apad,atrim=0:{total:.3f}[out]')
    cmd += ['-filter_complex', ';'.join(flt), '-map', '[out]', '-ar', '44100', '-ac', '2', str(out_audio)]
    subprocess.run(cmd, check=True)
    return spec, {'engines': sorted(engines), 'lines': len(clips), 'squeezed': squeezed, 'seconds': round(total, 1)}

def mux(video, audio, out):
    subprocess.run([_ffmpeg(), '-y', '-loglevel', 'error', '-i', str(video), '-i', str(audio), '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                    '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', str(out)], check=True)
