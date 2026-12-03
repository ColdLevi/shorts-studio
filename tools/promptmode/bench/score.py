#!/usr/bin/env python3
"""Score finished videos. Usage: score.py video.mp4 [more.mp4 ...]
Needs only python3 and ffmpeg (Termux: pkg install ffmpeg python)."""
import json, re, subprocess, sys

W, H = 68, 120
CHANGED = 0.002      # under 0.2% of pixels changing = still
MAX_STILL = 1.0      # seconds, while there is sound
MAX_PAUSE = 0.6      # seconds of silence mid-video
LUFS, LUFS_TOL = -14.0, 1.5

def run(args):
    return subprocess.run(args, capture_output=True, check=True)

def score(path):
    info = json.loads(run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', path]).stdout)
    v = next(s for s in info['streams'] if s['codec_type'] == 'video')
    dur = float(info['format']['duration'])
    log = run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-vn',
               '-af', 'silencedetect=noise=-35dB:d=0.25,ebur128', '-f', 'null', '-']).stderr.decode(errors='replace')
    starts = [float(x) for x in re.findall(r'silence_start: (-?[\d.]+)', log)]
    ends = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', log)]
    sil = [(max(0, s), ends[i] if i < len(ends) else dur) for i, s in enumerate(starts)]
    loud = re.findall(r'I:\s+(-?[\d.]+) LUFS', log)
    lufs = float(loud[-1]) if loud else None
    raw = run(['ffmpeg', '-v', 'error', '-i', path, '-an', '-vf', f'fps=10,scale={W}:{H},format=gray',
               '-f', 'rawvideo', '-']).stdout
    n = W*H
    frames = [raw[i:i+n] for i in range(0, len(raw)-n+1, n)]
    spoken = lambda t: not any(s <= t < e for s, e in sil)
    stills, start = [], None
    for i in range(1, len(frames)+1):
        still = i < len(frames) and spoken(i/10) and \
            sum(abs(a-b) > 8 for a, b in zip(frames[i], frames[i-1])) < CHANGED*n
        if still and start is None: start = i-1
        if not still and start is not None:
            if (i-1-start)/10 > MAX_STILL: stills.append((start/10, (i-1)/10))
            start = None
    pauses = [(s, e) for s, e in sil if s > 0.5 and e < dur-1.0 and e-s > MAX_PAUSE]
    checks = {
        'size 1080x1920': (v['width'], v['height']) == (1080, 1920),
        'no frozen picture while talking': not stills,
        'no long pauses': not pauses,
        'loudness near -14': lufs is not None and abs(lufs-LUFS) <= LUFS_TOL,
    }
    return dict(file=path, seconds=round(dur, 1), lufs=lufs, still=stills,
                pauses=[(round(s, 1), round(e, 1)) for s, e in pauses], checks=checks)

if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit(__doc__)
    total = passed = 0
    for p in sys.argv[1:]:
        try:
            r = score(p)
        except Exception as e:  # unreadable or video-only file: report and carry on
            print(f"\n{p}  SKIPPED: {e}"); continue
        print(f"\n{p}  {r['seconds']}s  {r['lufs']} LUFS")
        for k, ok in r['checks'].items():
            print(f"  {'ok  ' if ok else 'FAIL'} {k}")
            total += 1; passed += ok
        if r['still']: print('  still at:', r['still'])
        if r['pauses']: print('  pauses at:', r['pauses'])
    print(f"\nTOTAL {passed}/{total}")
