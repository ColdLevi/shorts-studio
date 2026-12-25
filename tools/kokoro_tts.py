import os, urllib.request

BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
FILES = ["kokoro-v1.0.onnx", "voices-v1.0.bin"]

def speak(text, out="voice.wav", voice="am_michael", speed=1.0):
    import soundfile as sf
    from kokoro_onnx import Kokoro
    for f in FILES:
        if not os.path.exists(f):
            urllib.request.urlretrieve(BASE + f, f + ".part")
            os.rename(f + ".part", f)
    audio, rate = Kokoro(*FILES).create(text, voice=voice, speed=speed, lang="en-gb" if voice.startswith("b") else "en-us")
    sf.write(out, audio, rate)
    return out
