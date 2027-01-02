"""Piper TTS samples: synthesize the standard hook with top English Piper voices and send to Telegram.
Mirrors tools/voice_samples.py so the clips are directly comparable with the edge-tts samples."""
import glob, os, subprocess, sys, traceback, wave

TEXT = "Your savings are losing value every single year, and your bank is quietly making money off it. Here is how that actually works."
VOICES = [
    "en_US-lessac-high",
    "en_US-ryan-high",
    "en_GB-cori-high",
    "en_US-ljspeech-high",
    "en_US-hfc_female-medium",
    "en_US-amy-medium",
    "en_US-norman-medium",
    "en_US-sam-medium",
    "en_GB-alba-medium",
    "en_GB-jenny_dioco-medium",
    "en_GB-northern_english_male-medium",
    "en_US-kusal-medium",
]
DATA_DIR = "piper-voices"


def synth(key):
    """Download the voice files once, synthesize TEXT, return the wav path."""
    if not glob.glob(os.path.join(DATA_DIR, "**", key + ".onnx"), recursive=True):
        subprocess.run([sys.executable, "-m", "piper_tts.download_voices", key, "--data-dir", DATA_DIR], check=True)
    model = glob.glob(os.path.join(DATA_DIR, "**", key + ".onnx"), recursive=True)[0]
    from piper_tts import PiperVoice
    voice = PiperVoice.load(model)
    wav = os.path.join("vs-out", key + ".wav")
    with wave.open(wav, "wb") as f:
        voice.synthesize_wav(TEXT, f)
    return wav


def main():
    tok, chat = os.environ["TG"], os.environ["CHAT"]
    os.makedirs("vs-out", exist_ok=True)
    sent = 0
    for key in VOICES:
        out = "vs-out/" + key + ".mp3"
        try:
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", synth(key), out], check=True)
        except Exception as e:
            print("failed", key, repr(e)[:200], flush=True)
            traceback.print_exc()
            continue
        r = subprocess.run(["curl", "-sS", "-o", "/dev/null", "-w", "%{http_code}", "-F", "chat_id=" + chat, "-F", "audio=@" + out, "-F", "title=piper " + key, "-F", "caption=piper " + key, "https://api.telegram.org/bot" + tok + "/sendAudio"], capture_output=True, text=True)
        print("sent", key, "http", r.stdout, flush=True)
        sent += r.stdout.strip() == "200"
    if not sent:
        raise SystemExit("no samples reached Telegram")


if __name__ == "__main__":
    main()
