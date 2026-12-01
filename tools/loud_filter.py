#!/usr/bin/env python3
"""Prints the ffmpeg -af value for a two-pass loudness match to -14 LUFS (true peak -1.5, LRA 11).
usage: loud_filter.py in.mp4
Never fails: if measuring does not work it prints the old one-pass filter."""
import json, re, subprocess, sys

BASE = "loudnorm=I=-14:TP=-1.5:LRA=11"

def main():
    try:
        r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", sys.argv[1], "-vn",
                            "-af", BASE + ":print_format=json", "-f", "null", "-"],
                           capture_output=True, text=True, timeout=300)
        d = json.loads(re.findall(r"\{[^{}]*\}", r.stderr, re.S)[-1])
        vals = [float(d[k]) for k in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")]
        if any(v != v or abs(v) == float("inf") for v in vals):
            raise ValueError("silent or unmeasurable audio")
        i, tp, lra, th, off = vals
        print("%s:measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s:linear=true" % (BASE, i, tp, lra, th, off))
    except Exception as e:
        print(BASE)
        print("loud_filter: measuring failed, one-pass used:", e, file=sys.stderr)

main()
