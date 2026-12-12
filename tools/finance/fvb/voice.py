"""Text-to-speech for the finance videos: edge-tts (same service the Studio uses), gTTS as backup.
FIN_TTS=tone makes silent-ish test tones instead (used by the tests, never in production)."""
import asyncio, os, re, subprocess, time
from .engine import _ffmpeg

def voice_name(): return os.getenv('FIN_VOICE') or os.getenv('TTS_VOICE') or 'en-NG-AbeoNeural'

def clean(text):
    t = re.sub(r'[^\w\s$%.,!?\'"&:;()+/-]', ' ', str(text))     # drop emoji and decoration
    return re.sub(r'\s+', ' ', t.replace('&', ' and ')).strip()

def duration(path):
    r = subprocess.run([_ffmpeg(), '-i', str(path)], capture_output=True, text=True)
    m = re.search(r'Duration: (\d+):(\d+):([\d.]+)', r.stderr)
    if not m: raise RuntimeError(f'cannot read the length of {path}')
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))

def _tone(text, path):
    d = 0.18 + 0.33 * len(text.split())
    subprocess.run([_ffmpeg(), '-y', '-loglevel', 'error', '-f', 'lavfi', '-i', f'sine=frequency=220:duration={d:.3f}', '-c:a', 'libmp3lame', str(path)], check=True)

def _edge(text, path):
    import edge_tts
    async def go(): await edge_tts.Communicate(text, voice_name(), rate=os.getenv('FIN_RATE', '+0%')).save(str(path))
    asyncio.run(go())

def _gtts(text, path):
    from gtts import gTTS
    gTTS(text, lang='en').save(str(path))

def synth(text, path):
    """Write the spoken line to path (mp3). Returns which engine worked."""
    text = clean(text)
    if not text: raise RuntimeError('nothing to say')
    if os.getenv('FIN_TTS') == 'tone': _tone(text, path); return 'tone'
    err = None
    for attempt in range(3):
        try:
            _edge(text, path)
            if os.path.getsize(path) > 800: return 'edge-tts'
        except Exception as e:   # noqa: BLE001
            err = e; time.sleep(2 * (attempt + 1))
    try:
        _gtts(text, path)
        if os.path.getsize(path) > 800: return 'gtts'
    except Exception as e:   # noqa: BLE001
        err = e
    raise RuntimeError(f'voice failed: {str(err)[:120]}')
