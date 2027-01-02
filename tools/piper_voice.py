"""Piper local TTS for build_short.voice(): free, offline neural voices (github.com/OHF-Voice/piper1-gpl).

Voice names are Piper keys like "en_US-lessac-high" or "en_GB-cori-high".
The model is downloaded once into piper-voices/ and reused after that (set PIPER_DIR to override).
Output is mp3 via ffmpeg; word timings are estimated from the audio duration in build_short.voice(),
same as the Kokoro/gTTS paths.
"""
import glob, json, os, subprocess, sys, wave


def _data_dir():
    return os.environ.get("PIPER_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "piper-voices")


def _model_path(key, data_dir):
    hits = glob.glob(os.path.join(data_dir, "**", key + ".onnx"), recursive=True)
    if not hits:
        subprocess.run([sys.executable, "-m", "piper_tts.download_voices", key, "--data-dir", data_dir], check=True)
        hits = glob.glob(os.path.join(data_dir, "**", key + ".onnx"), recursive=True)
    if not hits:
        raise RuntimeError("piper voice not found after download: " + key)
    return hits[0]


def speak_piper(text, key, rate, path):
    """Synthesize `text` with Piper voice `key` to audio file `path` (mp3). `rate` is edge-tts style, e.g. "+10%"."""
    data_dir = _data_dir()
    os.makedirs(data_dir, exist_ok=True)
    model = _model_path(key, data_dir)
    from piper_tts import PiperVoice, SynthesisConfig
    voice = PiperVoice.load(model)
    speed = max(0.5, min(2.0, 1 + float((rate or "+0%").rstrip("%")) / 100))
    with open(model + ".json") as f:
        base = float((json.load(f).get("inference") or {}).get("length_scale") or 1.0)
    wav = path + ".piper.wav"
    try:
        with wave.open(wav, "wb") as f:
            voice.synthesize_wav(text, f, syn_config=SynthesisConfig(length_scale=base / speed))
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", wav, path], check=True)
    finally:
        if os.path.exists(wav):
            os.remove(wav)
    return path
