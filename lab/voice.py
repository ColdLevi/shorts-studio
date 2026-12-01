# Voice-over: one line per scene, sped up only if it would overrun, then mixed onto the render.
import subprocess as s
LINES = [(0.5, "Your brain is hiding things from you."), (5.2, "Your eyes jump about three times every second."),
         (10.2, "In each jump, your brain turns the blur way down."), (15.2, "Try it. Look from one eye to the other in a mirror."),
         (20.2, "You will never catch your eyes moving.")]
inputs, chains = [], []
for i, (at, text) in enumerate(LINES):
    mp3 = "lab-out/v%d.mp3" % i
    s.run(["edge-tts", "--voice", "en-US-AndrewNeural", "--text", text, "--write-media", mp3], check=True)
    dur = float(s.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp3]))
    room = (LINES[i + 1][0] if i + 1 < len(LINES) else 23.8) - at - 0.15
    inputs += ["-i", mp3]
    chains.append("[%d:a]atempo=%.3f,adelay=%d:all=1[a%d]" % (i + 1, max(1.0, dur / room), at * 1000, i))
mix = ";".join(chains) + ";" + "".join("[a%d]" % i for i in range(len(LINES))) + "amix=inputs=%d:normalize=0,apad,loudnorm=I=-14:TP=-1.5:LRA=11[a]" % len(LINES)
s.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "lab-out/silent.mp4", *inputs, "-filter_complex", mix, "-map", "0:v", "-map", "[a]",
       "-c:v", "copy", "-c:a", "aac", "-ar", "48000", "-b:a", "192k", "-t", "24", "-movflags", "+faststart", "lab-out/final.mp4"], check=True)
