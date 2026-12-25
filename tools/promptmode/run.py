#!/usr/bin/env python3
"""Prompt mode: prompt -> (spoken lines + Remotion code) -> voice-first timing
-> check / preview / fix loop -> final render -> pm-out/final.mp4

Security: model-written code is compiled and rendered in subprocesses that get a scrubbed
environment (no API keys, no tokens). The API key only lives in this parent process.
"""
import base64
import json
import os
import pathlib
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import voice_first  # noqa: E402
import recipes_build  # noqa: E402
import art  # noqa: E402
import artcheck  # noqa: E402
import library  # noqa: E402
import stylepack  # noqa: E402

RM = ROOT / "remotion"
SRC = RM / "src" / "promptmode"
OUT = pathlib.Path(os.environ.get("PM_OUT") or ROOT / "pm-out")
ENTRY = "src/promptmode/entry.tsx"
COMP = "PromptVideo"
MAX_ROUNDS = int(os.environ.get("PM_MAX_ROUNDS", "4"))
REVIEW = os.environ.get("PM_REVIEW", "1") == "1"
PROVIDER = (os.environ.get("PM_PROVIDER") or "gemini").strip().lower()
VOICE = os.environ.get("PM_VOICE", "en-US-AndrewNeural")
RENDERER = (os.environ.get("PM_RENDERER") or "remotion").strip().lower()   # hyperframes | remotion
MODE = (os.environ.get("PM_MODE") or "recipes").strip().lower()   # recipes | freeform
HF = OUT / "hf"
GSAP_URL = "https://cdn.jsdelivr.net/npm/gsap@3.12.5/dist/gsap.min.js"
COMP_ID = "prompt-video"
LAST_MODEL = ""

SAFE_ENV = {k: v for k, v in os.environ.items()
            if k in ("PATH", "HOME", "LANG", "LC_ALL", "TMPDIR", "RUNNER_TEMP", "XDG_CACHE_HOME")}
SAFE_ENV["CI"] = "1"


def log(msg):
    print(msg, flush=True)
    OUT.mkdir(exist_ok=True)
    with open(OUT / "log.txt", "a") as f:
        f.write(msg + "\n")


# ---------------------------------------------------------------- model calls
class ModelUnavailable(RuntimeError):
    """The model can't serve this request. permanent=True: refused for this key (free tier, no
    access, not found). permanent=False: temporarily busy or unreachable."""

    def __init__(self, msg, permanent=True):
        super().__init__(msg)
        self.permanent = permanent


def post_json(url, headers, body, timeout=400, attempts=2):
    data = json.dumps(body).encode()
    last = None
    for attempt in range(1, attempts + 1):
        req = urllib.request.Request(url, data=data,
                                     headers={"Content-Type": "application/json", **headers})
        try:
            return json.load(urllib.request.urlopen(req, timeout=timeout))
        except urllib.error.HTTPError as e:
            txt = e.read().decode(errors="replace")
            last = f"HTTP {e.code}: {txt[:300]}"
            if e.code in (403, 404) or (e.code == 429 and re.search(r"limit:\s*0\b|free_tier|billing", txt)):
                raise ModelUnavailable(last, permanent=True)
            if e.code in (429, 500, 502, 503, 504, 529):
                if attempt < attempts:
                    time.sleep(20)
                continue
            raise RuntimeError(f"model call failed: {last}")
        except Exception as e:  # noqa: BLE001  (timeouts, resets)
            last = repr(e)
            if attempt < attempts:
                time.sleep(10)
    raise ModelUnavailable(f"busy or unreachable: {last}", permanent=False)


# Free-tier friendly order. gemini-4-carbon / gemini-4-argon are paid only: opt in with GEMINI_MODEL.
FREE_FIRST = ("gemini-4-hydrogen", "gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.6-flash")
_cands = None
_idx = 0


def gemini_candidates():
    forced = (os.environ.get("GEMINI_MODEL") or "").strip()
    if forced:
        return [forced]
    req = urllib.request.Request(
        "https://generativelanguage.googleapis.com/v1beta/models?pageSize=200",
        headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]})
    data = json.load(urllib.request.urlopen(req, timeout=60))
    names = [m["name"].split("/", 1)[1] for m in data.get("models", [])
             if "generateContent" in m.get("supportedGenerationMethods", [])]
    out = [n for n in FREE_FIRST if n in names]
    out += [n for n in names if re.fullmatch(r"gemini-3\.5-flash(-lite)?", n)]
    if not out:
        raise RuntimeError("none of the expected Gemini models are visible to this key; set GEMINI_MODEL")
    return out


def _b64(path):
    return base64.b64encode(pathlib.Path(path).read_bytes()).decode()


def _gemini_once(model, system, messages):
    contents = []
    for m in messages:
        parts = [{"text": m["text"]}]
        for img in m.get("images", []):
            parts.append({"inlineData": {"mimeType": "image/jpeg", "data": _b64(img)}})
        contents.append({"role": "user" if m["role"] == "user" else "model", "parts": parts})
    gen = {"maxOutputTokens": 32768}
    if model.startswith("gemini-4-"):
        gen["thinkingConfig"] = {"thinkingLevel": "medium"}   # default is high: slower, more tokens
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    hdr = {"x-goog-api-key": os.environ["GEMINI_API_KEY"]}
    while True:
        body = {"systemInstruction": {"parts": [{"text": system}]}, "contents": contents,
                "generationConfig": gen}
        try:
            resp = post_json(url, hdr, body)
            break
        except ModelUnavailable:
            raise
        except RuntimeError as e:
            if "thinkingConfig" in gen and "thinking" in str(e).lower():
                log(f"{model} rejected thinkingConfig; retrying without it")
                gen.pop("thinkingConfig")
                continue
            raise
    cand = (resp.get("candidates") or [{}])[0]
    text = "".join(p.get("text", "") for p in cand.get("content", {}).get("parts", [])
                   if not p.get("thought"))
    if not text:
        raise RuntimeError(f"empty reply from {model}: {cand.get('finishReason')} {resp.get('promptFeedback')}")
    return text


_dead = set()
_cool = {}


def call_gemini(system, messages):
    """Try the best model first on every call. Models refused for this key are skipped for the
    run; busy models are skipped for 2 minutes so a short overload does not drag us down."""
    global _cands, LAST_MODEL
    if _cands is None:
        _cands = gemini_candidates()
        log("gemini models to try, in order: " + ", ".join(_cands))
    last = None
    for pass_no in range(3):
        usable = [m for m in _cands if m not in _dead]
        if not usable:
            break
        ready = [m for m in usable if _cool.get(m, 0) <= time.time()]
        if not ready:
            wait = min(60, max(5, min(_cool[m] for m in usable) - time.time()))
            log(f"every usable model is cooling down; waiting {wait:.0f}s")
            time.sleep(wait)
            continue
        for model in ready:
            try:
                text = _gemini_once(model, system, messages)
                LAST_MODEL = model
                log(f"model used: {model}")
                return text
            except ModelUnavailable as e:
                last = e
                log(f"{model} {'refused' if e.permanent else 'busy'}: {str(e)[:120]}")
                if e.permanent:
                    _dead.add(model)
                else:
                    _cool[model] = time.time() + 120
    raise RuntimeError("no Gemini model answered: " + str(last)[:200])


def call_claude(system, messages):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError("provider 'claude' needs the ANTHROPIC_API_KEY secret")
    model = os.environ.get("PM_CLAUDE_MODEL", "claude-sonnet-5-5")
    global LAST_MODEL
    LAST_MODEL = model
    msgs = []
    for m in messages:
        blocks = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                               "data": _b64(img)}} for img in m.get("images", [])]
        blocks.append({"type": "text", "text": m["text"]})
        msgs.append({"role": m["role"], "content": blocks})
    resp = post_json("https://api.anthropic.com/v1/messages",
                     {"x-api-key": key, "anthropic-version": "2023-06-01"},
                     {"model": model, "max_tokens": 16000, "system": system, "messages": msgs})
    text = "".join(b.get("text", "") for b in resp.get("content", []) if b.get("type") == "text")
    if not text:
        raise RuntimeError(f"empty reply: {resp.get('stop_reason')}")
    return text


# ------------------------------------------------------------ parse and check
def parse_reply(text):
    def grab(tag):
        m = re.search(r"<<<" + tag + r">>>\s*(.*?)\s*<<<END>>>", text, re.S)
        return m.group(1).strip() if m else None

    code = grab("CODE")
    if code is None and grab("STORYBOARD"):
        code = grab("STORYBOARD")
    if code is None:  # model skipped the markers but gave a fenced block
        blocks = [b for b in re.findall(r"```(?:tsx|typescript|ts|jsx|html)?[ \t]*\n(.*?)```", text, re.S)
                  if "export" in b or "<html" in b.lower() or '"scenes"' in b]
        code = max(blocks, key=len) if blocks else None
    if code and code.lstrip().startswith("{"):
        code = code.strip() + "\n"
    elif code:
        code = re.sub(r"^```[a-zA-Z]*[ \t]*\n", "", code)
        code = re.sub(r"\n```\s*$", "", code).strip() + "\n"
    raw_lines = grab("LINES") or ""
    lines = [re.sub(r"^\s*(?:\d+[.)]|[-*\u2022])\s*", "", ln).strip()
             for ln in raw_lines.splitlines() if ln.strip()]
    return {"title": (grab("TITLE") or "").strip()[:80], "lines": lines, "code": code}


BANNED = [
    (r"\bfetch\s*\(", "fetch()"), (r"XMLHttpRequest", "XMLHttpRequest"), (r"WebSocket", "WebSocket"),
    (r"staticFile\s*\(", "staticFile()"), (r"<Img\b", "<Img>"),
    (r"<OffthreadVideo\b", "<OffthreadVideo>"),
    (r"\brequire\s*\(", "require()"), (r"\bimport\s*\(", "dynamic import()"),
    (r"\beval\s*\(", "eval()"), (r"new\s+Function\b", "new Function"),
    (r"\bprocess\.", "process.*"), (r"child_process", "child_process"),
    (r"localStorage|sessionStorage|document\.cookie", "browser storage"),
    (r"Math\.random", "Math.random (use random('seed') from remotion)"),
    (r"Date\.now|new\s+Date\s*\(", "Date"),
    (r"\buseFrame\b", "useFrame (3D motion must come from useCurrentFrame)"),
    (r"(?<![\w.])transition\s*:\s*['\"`][^'\"`]*(ease|linear|all |opacity|transform|\d\s*m?s)", "CSS transition (it does not render; use interpolate)"),
    (r"(?<![\w.])animation\s*:\s*['\"`]|@keyframes|className\s*=\s*['\"][^'\"]*\banimate-", "CSS animation (it does not render; use useCurrentFrame)"),
]


def check_remotion(code):
    errs = []
    if len(code) > 90_000:
        errs.append("file is too large (over 90 KB); simplify")
    for mod in re.findall(r"(?:from|import)\s*['\"]([^'\"]+)['\"]", code):
        ok = mod in ("react", "remotion", "./kit",
            "three", "@remotion/three", "@react-three/fiber", "@remotion/media", "@remotion/effects", "@remotion/transitions", "@remotion/shapes", "@remotion/rough-notation",
            "@remotion/paths", "@remotion/shapes", "@remotion/noise") or re.fullmatch(
            r"@remotion/transitions(/(fade|slide|wipe|flip|clock-wipe))?", mod) or re.fullmatch(r"@remotion/google-fonts/[A-Za-z0-9]+", mod)
        if not ok:
            errs.append(f"import not allowed: '{mod}' (only react, remotion, ./kit, @remotion/google-fonts/<Font>, three, @remotion/three, @react-three/fiber, @remotion/media, @remotion/effects, @remotion/transitions, @remotion/shapes, @remotion/rough-notation, @remotion/paths, shapes, noise, transitions)")
    if not re.search(r"export\s+(const|function)\s+Video\b", code):
        errs.append("missing `export const Video` (or `export function Video`)")
    if "scenes" not in code:
        errs.append("code never uses the `scenes` prop; timing must come from it")
    for words, tag, name in (
        (r"\b(mountains?|canyons?|cliffs?|glaciers?)\b", "<Terrain", "Terrain"),
        (r"\b(forests?|woodlands?|jungles?|pines?|trees?)\b", "<Forest", "Forest"),
        (r"\b(meadows?|grasslands?|prairies?|pastures?|grass)\b", "<Meadow", "Meadow"),
        (r"\b(snowfall|snowing|blizzard)\b", "<Snowfall", "Snowfall")):
        if re.search(words, code.replace('kind="tree"', ''), re.I) and tag not in code:
            errs.append(f"the code shows {name.lower()}-type scenery but never uses <{name}> from ./kit. "
                        f"Use <{name}> (see the Kit docs) instead of drawing flat shapes, or remove it")
    for pat, label in BANNED:
        if re.search(pat, code):
            errs.append(f"not allowed: {label}")
    for m in re.finditer(r"fontSize\s*[:=]\s*\{?\s*['\"]?(\d+(?:\.\d+)?)", code):
        if float(m.group(1)) < 54:
            errs.append(f"fontSize {m.group(1)} is too small (minimum 72, never below 54)")
            break
    if len(re.findall(r"borderRadius\s*[:=]\s*\{?\s*['\"]?\d", code)) >= 3:
        errs.append("pixel borderRadius used repeatedly: that is the card/pill look. "
                    "Draw shapes with SVG or borderRadius '50%' only")
    for url in re.findall(r"https?://[^\s'\"`)]+", code):
        if not (url.startswith("http://www.w3.org/") or (url.startswith("https://remotion.media/") and url.endswith(".wav"))):
            errs.append(f"URL in code not allowed: {url[:60]}")
    for m in re.finditer(r"interpolate\s*\(\s*[^,]+,\s*\[([^\]]+)\]", code):
        try:
            nums = [float(x.strip()) for x in m.group(1).split(",")]
        except ValueError:
            continue
        if any(b <= a for a, b in zip(nums, nums[1:])):
            errs.append(f"interpolate input range must be strictly increasing: [{m.group(1).strip()}]")
    for pid in re.findall(r"<DepthPhoto[^>]*?\bid=[\"']([A-Za-z0-9_-]+)[\"']", code):
        if not (pathlib.Path(__file__).resolve().parents[2] / "media" / "gen" / (pid + ".jpg")).exists():
            errs.append(f"photo id '{pid}' does not exist; use only ids from 'Photos ready', otherwise Terrain/Forest")
    return errs


# ----------------------------------------------------------------- rendering
def run(cmd, cwd, timeout):
    try:
        p = subprocess.run(cmd, cwd=str(cwd), env=SAFE_ENV, capture_output=True,
                           text=True, timeout=timeout)
        return p.returncode, (p.stdout or "") + "\n" + (p.stderr or "")
    except subprocess.TimeoutExpired as e:
        part = ""
        for s_ in (e.stdout, e.stderr):
            if s_:
                part += (s_ if isinstance(s_, str) else s_.decode("utf-8", "replace")) + "\n"
        return 124, f"timed out after {timeout}s. Last output:\n" + part[-2500:]


def tail(text, n=2800):
    text = text.strip()
    return text if len(text) <= n else "...\n" + text[-n:]


def write_timings(t):
    SRC.mkdir(parents=True, exist_ok=True)
    (SRC / "timings.ts").write_text(
        "// generated by tools/promptmode/run.py\nexport const timings: any = "
        + json.dumps({k: t[k] for k in ("fps", "width", "height", "total", "scenes")}, indent=2) + ";\n")


def render_preview_remotion(code):
    (SRC / "Video.tsx").write_text(code)
    preview = OUT / "preview.mp4"
    preview.unlink(missing_ok=True)
    rc, out = run(["npx", "remotion", "render", ENTRY, COMP, str(preview), "--scale=0.35",
                   "--crf=32", "--concurrency=2", "--log=verbose"], RM, 900)
    if rc != 0 or not preview.exists():
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "render_log.txt").write_text(f"exit code {rc}\n" + out)
        return [f"The render failed (exit code {rc}). Tail of the render log:\n" + (tail(out) or "(no output at all)")]
    return []



# ------------------------------------------------------------------ HyperFrames
HF_BANNED = [
    (r"setTimeout|setInterval|requestAnimationFrame", "wall-clock timers (breaks seeking)"),
    (r"\bDate\b", "Date"), (r"Math\.random", "Math.random"),
    (r"repeat\s*:\s*-1", "repeat: -1 (use a finite repeat)"),
    (r"@keyframes|\banimation\s*:|\btransition\s*:", "CSS animation/transition (use GSAP only)"),
    (r"\bfetch\s*\(|XMLHttpRequest|WebSocket", "network access"),
    (r"@import|<link\b", "external stylesheets"),
    (r"<(img|video|audio|canvas|iframe|object|embed)\b", "img/video/audio/canvas/iframe elements"),
    (r"\beval\s*\(|new\s+Function\b|\bimport\s*\(|type\s*=\s*[\"']module", "eval / modules"),
    (r"localStorage|sessionStorage|document\.cookie", "browser storage"),
]


def check_hf(code, n):
    errs = []
    if len(code) > 120_000:
        errs.append("file is too large (over 120 KB); simplify")
    if not re.search(r"<!doctype html>", code, re.I):
        errs.append("missing <!doctype html>")
    if not re.search(r"""<div\b[^>]*\bid=["']stage["']""", code):
        errs.append('missing the root <div id="stage" ...>')
    for i in range(n):
        if not re.search(rf"""data-scene=["']{i}["']""", code):
            errs.append(f'missing scene element with data-scene="{i}" (need exactly {n}, one per spoken line)')
    if re.search(rf"""data-scene=["']{n}["']""", code):
        errs.append(f"too many scene elements: there are only {n} spoken lines")
    if not re.search(r"paused\s*:\s*true", code):
        errs.append("the timeline must be created with gsap.timeline({ paused: true })")
    if not re.search(r"window\.__timelines\s*\[\s*[\"']" + COMP_ID + r"[\"']\s*\]\s*=", code):
        errs.append(f'the timeline must be registered as window.__timelines["{COMP_ID}"] = tl')
    if "window.SCENES" not in code and not re.search(r"\bSCENES\b", code):
        errs.append("timing must come from window.SCENES (seconds), never hardcoded")
    if GSAP_URL not in code:
        errs.append("missing the GSAP script tag with the exact pinned src from the contract")
    for src in re.findall(r"<script[^>]+\bsrc=[\"']([^\"']+)[\"']", code):
        if src != GSAP_URL:
            errs.append(f"external script not allowed: {src[:80]}")
    for pat, label in HF_BANNED:
        if re.search(pat, code):
            errs.append(f"not allowed: {label}")
    for url in re.findall(r"https?://[^\s'\"`)<>]+", code):
        if url != GSAP_URL and not url.startswith("http://www.w3.org/"):
            errs.append(f"URL not allowed: {url[:60]}")
    for m in re.finditer(r"font-size\s*:\s*(\d+(?:\.\d+)?)px", code):
        if float(m.group(1)) < 54:
            errs.append(f"font-size {m.group(1)}px is too small (minimum 72px, never below 54px)")
            break
    if len(re.findall(r"border-radius\s*:\s*\d+px", code)) >= 3:
        errs.append("px border-radius used repeatedly: that is the card/pill look. "
                    "Draw shapes with SVG or border-radius: 50% only")
    return errs


def _set_attrs(tag, attrs):
    for k in attrs:
        tag = re.sub(r"\s" + re.escape(k) + r"""\s*=\s*("[^"]*"|'[^']*')""", "", tag)
    extra = "".join(f' {k}="{v}"' for k, v in attrs.items())
    return re.sub(r"\s*/?>$", extra + ">", tag)


def inject_hf(html, timings):
    """Add the timing attributes and window.SCENES (seconds) that the model must not write itself."""
    fps = timings["fps"]
    scenes = [{"start": round(s["start"] / fps, 3), "dur": round(s["dur"] / fps, 3),
               "speakFrom": round(s["speakFrom"] / fps, 3), "speakFor": round(s["speakFor"] / fps, 3)}
              for s in timings["scenes"]]
    total = round(timings["total"] / fps, 3)
    problems = []

    html, n = re.subn(r"""<div\b[^>]*\bid=["']stage["'][^>]*>""",
                      lambda m: _set_attrs(m.group(0), {
                          "data-composition-id": COMP_ID, "data-start": "0",
                          "data-width": str(timings["width"]), "data-height": str(timings["height"]),
                          "data-duration": total}), html, count=1)
    if n != 1:
        problems.append('root <div id="stage"> not found')

    seen = set()

    def fix_scene(m):
        i = int(m.group(1))
        if i >= len(scenes) or i in seen:
            return m.group(0)
        seen.add(i)
        s = scenes[i]
        return _set_attrs(m.group(0), {"data-start": s["start"], "data-duration": s["dur"],
                                       "data-track-index": "0"})

    html = re.sub(r"""<div\b[^>]*\bdata-scene=["'](\d+)["'][^>]*>""", fix_scene, html)
    missing = [i for i in range(len(scenes)) if i not in seen]
    if missing:
        problems.append(f"scene elements missing for scenes {[i for i in missing]} (0-based)")

    tag = "<script>window.SCENES=" + json.dumps(scenes) + ";</script>"
    html, n = re.subn(r"<head[^>]*>", lambda m: m.group(0) + "\n" + tag, html, count=1)
    if n != 1:
        problems.append("missing <head> element")
    return html, problems


def hf_cmd(*args):
    return ["hyperframes", *args]


PREFLIGHT = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<script src="%s"></script>
<style>:root{--ink:#0b0f1a;--accent:#ff5a36}
html,body{margin:0;background:var(--ink)}
#stage{position:relative;width:1080px;height:1920px;overflow:hidden;background:var(--ink)}
.scene{position:absolute;inset:0;opacity:0}
#dot{position:absolute;left:340px;top:760px;width:400px;height:400px;border-radius:50%%;background:var(--accent)}
</style></head><body>
<div id="stage" data-composition-id="prompt-video" data-width="1080" data-height="1920">
<div class="scene clip" data-scene="0"><div class="scene-content"><div id="dot"></div></div></div>
</div>
<script>
const S = window.SCENES;
const tl = gsap.timeline({ paused: true });
tl.from("#dot", { scale: 0.2, duration: 0.6, ease: "power3.out" }, S[0].start + 0.1);
window.__timelines = window.__timelines || {};
window.__timelines["prompt-video"] = tl;
</script></body></html>
""" % GSAP_URL


def hf_preflight():
    """Render a tiny known-good composition BEFORE spending any model quota."""
    d = OUT / "hf_preflight"
    d.mkdir(parents=True, exist_ok=True)
    t = {"fps": 30, "width": 1080, "height": 1920, "total": 36,
         "scenes": [{"start": 0, "dur": 36, "speakFrom": 3, "speakFor": 24}]}
    html, probs = inject_hf(PREFLIGHT, t)
    (d / "index.html").write_text(html)
    out = d / "p.mp4"
    out.unlink(missing_ok=True)
    rc, log_out = run(hf_cmd("render", "--quality", "draft", "--fps", "24", "--workers", "1",
                             "-o", str(out)), d, 420)
    ok = rc == 0 and out.exists()
    lint_rc, lint_out = run(hf_cmd("lint"), d, 120)
    log(f"hyperframes preflight: render {'ok' if ok else 'FAILED'}, lint rc={lint_rc}")
    if not ok:
        log("preflight render output:\n" + tail(log_out))
    if lint_rc != 0:
        log("preflight lint output (lint will be skipped):\n" + tail(lint_out, 1200))
    return ok, lint_rc == 0


_lint_ok = True


def render_preview_hf(code, timings):
    html, probs = inject_hf(code, timings)
    if probs:
        return probs
    HF.mkdir(parents=True, exist_ok=True)
    (HF / "index.html").write_text(html)
    if _lint_ok:
        rc, out = run(hf_cmd("lint"), HF, 180)
        if rc != 0:
            return ["`hyperframes lint` reported errors:\n" + tail(out)]
    preview = OUT / "preview.mp4"
    preview.unlink(missing_ok=True)
    rc, out = run(hf_cmd("render", "--quality", "draft", "--fps", "24", "--workers", "2",
                         "-o", str(preview)), HF, 1200)
    if rc != 0 or not preview.exists():
        return ["The render failed. Tail of the render log:\n" + tail(out)]
    return []


def check_code(code, n_scenes):
    if recipes_active():
        return check_recipes(code, n_scenes)
    return check_hf(code, n_scenes) if RENDERER == "hyperframes" else check_remotion(code)


def try_render(code, timings):
    if recipes_active():
        return render_preview_recipes(code, timings)
    if RENDERER == "hyperframes":
        return render_preview_hf(code, timings)
    return render_preview_remotion(code)


def final_render(code, timings):
    video = OUT / "video.mp4"
    video.unlink(missing_ok=True)
    if recipes_active():
        story, errs = get_story(code, len(timings["scenes"]))
        if errs:
            return None, "\n".join(errs)
        _write_hf(recipes_build.assemble(story, timings, GSAP_URL, COMP_ID))
        rc, out = run(hf_cmd("render", "--quality", "standard", "--fps", "30", "--workers", "2",
                             "-o", str(video)), HF, 2400)
    elif RENDERER == "hyperframes":
        html, probs = inject_hf(code, timings)
        if probs:
            return None, "\n".join(probs)
        (HF / "index.html").write_text(html)
        rc, out = run(hf_cmd("render", "--quality", "standard", "--fps", "30", "--workers", "2",
                             "-o", str(video)), HF, 2400)
    else:
        (SRC / "Video.tsx").write_text(code)
        rc, out = run(["npx", "remotion", "render", ENTRY, COMP, str(video), "--codec=h264",
                       "--crf=22", "--concurrency=2", "--log=warn"], RM, 1800)
    return (video if rc == 0 and video.exists() else None), out


# ------------------------------------------------------------ recipe mode (no model code)
def recipes_active():
    return RENDERER == "hyperframes" and MODE == "recipes"


_story = None


_story_cache = {}


_art_rejects = 0
_round = 1
BEST_OF = max(1, min(3, int(os.environ.get("PM_BEST_OF") or "1")))
STYLE = None   # set in main() when a style pack is chosen


def score_candidate(text):
    """Lower is better: (hard problems, art findings, -scenes with art, -distinct recipes)."""
    parsed = parse_reply(text)
    if not 3 <= len(parsed["lines"]) <= 10 or not parsed["code"]:
        return (99, 0, 0, 0)
    story, errs = recipes_build.validate_storyboard(parsed["code"], len(parsed["lines"]))
    if errs:
        return (len(errs), 0, 0, 0)
    probs, _ = art.prepare_art(story)
    seen = artcheck.check_story(story, log, SAFE_ENV)
    return (len(probs), len(seen), -sum(1 for s in story["scenes"] if s.get("artSvg")),
            -len({s["recipe"] for s in story["scenes"]}))


def first_reply(call, system, messages):
    """Best of N (PM_BEST_OF, default 1). Each extra candidate is one extra model call."""
    reply = call(system, messages)
    if BEST_OF == 1 or not recipes_active():
        return reply
    global LAST_MODEL
    found = [(score_candidate(reply), 0, reply, LAST_MODEL)]
    for i in range(1, BEST_OF):
        try:
            other = call(system, messages)
        except RuntimeError as e:
            log(f"best-of: stopping early ({str(e)[:120]})")
            break
        found.append((score_candidate(other), i, other, LAST_MODEL))
    best = min(found)
    log("best-of scores: " + ", ".join(str(f[0]) for f in found) + f" -> picked #{best[1] + 1}")
    LAST_MODEL = best[3]
    return best[2]


def get_story(text, n):
    """Validate the storyboard, then resolve icons / sanitise drawn svgs (cached per storyboard text)."""
    key = (text, n)
    if key in _story_cache:
        return _story_cache[key]
    story, errs = recipes_build.validate_storyboard(text, n)
    if story:
        if STYLE:
            story["style"] = STYLE["id"]
        probs, notes = art.prepare_art(story)
        for note in notes:
            log("art note: " + note)
        if not probs:
            global _art_rejects
            seen = artcheck.check_story(story, log, SAFE_ENV)
            if seen and _art_rejects < 2 and _round < MAX_ROUNDS - 1:   # never spend the last rounds on art
                _art_rejects += 1
                return None, seen   # not cached: a resent storyboard is judged again
            elif seen:
                log("art note: shipping despite: " + "; ".join(seen))
        if probs:
            story, errs = None, probs
        else:
            got = [(i + 1, s.get("artSrc"), s.get("artIcon") or "") for i, s in enumerate(story["scenes"]) if s.get("artSrc")]
            log("art: " + ", ".join(f"scene {i}: {src} {ic}".strip() for i, src, ic in got))
    _story_cache[key] = (story, errs)
    return story, errs


def check_recipes(text, n):
    return get_story(text, n)[1]


def _write_hf(html):
    HF.mkdir(parents=True, exist_ok=True)
    (HF / "index.html").write_text(html)


def render_preview_recipes(text, timings):
    story, errs = get_story(text, len(timings["scenes"]))
    if errs:
        return errs
    _write_hf(recipes_build.assemble(story, timings, GSAP_URL, COMP_ID))
    if _lint_ok:
        rc, out = run(hf_cmd("lint"), HF, 180)
        if rc != 0:
            log("lint reported problems (continuing, the model cannot fix engine-side lint):\n" + tail(out, 800))
    preview = OUT / "preview.mp4"
    preview.unlink(missing_ok=True)
    rc, out = run(hf_cmd("render", "--quality", "draft", "--fps", "24", "--workers", "2",
                         "-o", str(preview)), HF, 1200)
    if rc != 0 or not preview.exists():
        return ["The render failed. Tail of the render log:\n" + tail(out)]
    return []


def pixel(video, t, x, y):
    r_ = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(t), "-i", str(video), "-frames:v", "1",
                         "-vf", f"crop=1:1:{x}:{y},format=rgb24", "-f", "rawvideo", "-"], capture_output=True)
    return tuple(r_.stdout[:3]) if len(r_.stdout) >= 3 else None


def recipes_preflight():
    """Render a one-scene recipe composition and check the hero is really drawn."""
    d = OUT / "hf_preflight"
    d.mkdir(parents=True, exist_ok=True)
    story = {"palette": {"ink": "#0b1020", "soft": "#1b2a4a", "paper": "#f3eee4", "accent": "#ff5a36"},
             "scenes": [{"recipe": "ripple", "shape": "circle", "bg": "ink", "tone": "accent",
                         "dir": "right", "count": 5, "word": "TEST"}]}
    t = {"fps": 30, "width": 1080, "height": 1920, "total": 90,
         "scenes": [{"start": 0, "dur": 90, "speakFrom": 8, "speakFor": 60}]}
    (d / "index.html").write_text(recipes_build.assemble(story, t, GSAP_URL, COMP_ID))
    out = d / "p.mp4"
    out.unlink(missing_ok=True)
    rc, log_out = run(hf_cmd("render", "--quality", "draft", "--fps", "24", "--workers", "1", "-o", str(out)), d, 420)
    lint_rc, lint_out = run(hf_cmd("lint"), d, 120)
    visible = False
    if rc == 0 and out.exists():
        c = pixel(out, 2.0, 540, 1010)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "2.0", "-i", str(out), "-frames:v", "1",
                        "-vf", "scale=270:480", "-q:v", "4", str(OUT / "frame_preflight.jpg")])
        ink = (0x0b, 0x10, 0x20)
        visible = bool(c) and sum(abs(a - b) for a, b in zip(c, ink)) > 120
        log(f"recipes preflight: render ok, centre pixel {c}, hero visible={visible}, lint rc={lint_rc}")
    else:
        log("recipes preflight render FAILED:\n" + tail(log_out))
    if lint_rc != 0:
        log("preflight lint output (lint will be skipped):\n" + tail(lint_out, 1200))
    return (rc == 0 and out.exists() and visible), lint_rc == 0


STILL = 0.12        # mean 0-255 pixel change per 0.1 s below this = frozen picture
MAX_STILL = 1.0     # seconds of frozen picture allowed while the voice speaks


def motion_profile(preview):
    """Mean absolute pixel change for every 0.1 s step of the preview (pure python, no numpy)."""
    raw = OUT / "motion.raw"
    raw.unlink(missing_ok=True)
    w, h = 72, 128
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(preview), "-vf",
                    f"fps=10,scale={w}:{h},format=gray", "-f", "rawvideo", str(raw)])
    if not raw.exists():
        return []
    data = raw.read_bytes()
    size = w * h
    frames = [data[i * size:(i + 1) * size] for i in range(len(data) // size)]
    return [sum(abs(a - b) for a, b in zip(frames[i], frames[i + 1])) / size
            for i in range(len(frames) - 1)]


def check_motion(timings, d=None):
    if d is None:
        d = motion_profile(OUT / "preview.mp4")
    if not d:
        return []
    fps = timings["fps"]
    problems = []
    for i, s in enumerate(timings["scenes"]):
        t0 = (s["start"] + s["speakFrom"]) / fps
        t1 = min((s["start"] + s["speakFrom"] + s["speakFor"]) / fps, (s["start"] + s["dur"]) / fps)
        a, b = int(t0 * 10), min(int(t1 * 10), len(d))
        run = best = 0
        best_end = a
        for k in range(a, b):
            run = run + 1 if d[k] < STILL else 0
            if run > best:
                best, best_end = run, k + 1
        if best / 10 > MAX_STILL:
            problems.append(
                f"Scene {i + 1}: the picture is frozen for {best / 10:.1f}s while the voice is still "
                f"speaking (around {(best_end - best) / 10:.1f}s to {best_end / 10:.1f}s of the video). "
                + ("Add long, slow GSAP tweens that span the whole scene (drift, rotation, scale pulse) "
                   "so something always moves while the line is spoken. Entrances that finish early do not count."
                   if RENDERER == "hyperframes" else
                   "Something must keep moving through the whole spoken line: endless drift, rotation, "
                   "pulsing or flowing elements driven by sin/cos of the frame, or the hero object "
                   "progressing. Entrance springs that finish early do not count."))
    return problems


def extract_frames(timings):
    scenes = timings["scenes"]
    fracs = (0.25, 0.75) if len(scenes) <= 6 else (0.5,)
    paths = []
    for i, s in enumerate(scenes):
        for f in fracs:
            sec = (s["start"] + s["dur"] * f) / timings["fps"]
            p = OUT / f"frame_s{i + 1}_{int(f * 100)}.jpg"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{sec:.2f}",
                            "-i", str(OUT / "preview.mp4"), "-frames:v", "1", "-q:v", "4", str(p)])
            if p.exists():
                paths.append(str(p))
    return paths


def fix_text(problems):
    tag = "STORYBOARD" if recipes_active() else "CODE"
    what = "the complete corrected storyboard JSON" if recipes_active() else "the complete corrected file"
    return (f"Your answer failed these checks:\n{problems}\n\nReturn ONLY a <<<{tag}>>> ... <<<END>>> block "
            f"with {what}. Keep the spoken lines unchanged; do not output LINES.")


# SKETCH BEGIN
SKETCH = False
SKETCH_REVIEW = ("These are frames from your rendered video, in order: for each scene, a frame at 25% and at "
                 "75% of the scene (scene 1 first). The picture is landscape 16:9, 1920x1080, a dark-sketch "
                 "explainer on a black canvas.\n"
                 "Check: is text clipped, overlapping or too small to read? Do arrows start and end on the boxes "
                 "they connect? Does each scene show what its spoken line says, in the order it says it? Is a "
                 "scene crowded (more than 8 boxes) or nearly empty? Is red used for anything but failure? Are "
                 "labels missing on arrows? Is there an element that appears before the line names it?\n"
                 "If everything is fine, reply with exactly: OK\n"
                 "Otherwise reply with ONLY a <<<CODE>>> ... <<<END>>> block with the complete corrected "
                 "file, changing only what is needed. Keep the spoken lines unchanged.")


def want_sketch(prompt):
    if (os.environ.get("PM_STYLE") or "").strip().lower() == "sketch":
        return True
    return bool(re.search(r"dark[- ]?sketch|sketch explainer|16\s*:\s*9|landscape|youtube", prompt, re.I))


def sketch_system(base):
    head = base.split("# Kit:")[0]
    head = head.replace("a vertical video (1080x1920)", "a 16:9 video (1920x1080)")
    head = re.sub(r"^- Canvas is 1080x1920.*\n", "", head, flags=re.M)
    return head.rstrip() + "\n\n" + (HERE / "system_prompt_sketch.md").read_text()
# SKETCH END


def review_text():
    if recipes_active():
        return ("These are frames from your rendered video, in order: for each scene, a frame at 25% and at "
                "75% of the scene (scene 1 first), portrait 1080x1920.\n"
                "Check: does each scene's recipe and shape show what its spoken line says? Is the word "
                "readable and short? Is there enough contrast between the hero and the background? Do "
                "neighbouring scenes look different enough? Does the story build to a resolution?\n"
                "If everything is fine, reply with exactly: OK\n"
                "Otherwise reply with ONLY a <<<STORYBOARD>>> ... <<<END>>> block with the complete corrected "
                "JSON, changing only what is needed. Keep the spoken lines unchanged.")
    return REVIEW_FREEFORM


REVIEW_FREEFORM = ("These are frames from your rendered video, in order: for each scene, a frame at 25% and at "
               "75% of the scene (scene 1 first). The picture is portrait 1080x1920.\n"
               "Check against the hard bans and the quality rules: does any scene look like a UI card, "
               "panel or dashboard? Are there kicker labels, tags, pills, a title, or a printed sentence "
               "of the spoken line? Does any scene use flat stripes, blobs or panels for real scenery (mountain, canyon, river, plains, forest, sky, snow, clouds)? Does one big subject sit in the centre of every scene and hide the world? Does any cut use an object that does not belong in that place? Is the subject too large for a journey or place video? Does text overlap the subject? Is text clipped, overlapping or small? "
               "Are there empty or nearly empty frames, low contrast, colours outside your palette, or a "
               "scene that does not show what its line says?\n"
               "If everything is fine, reply with exactly: OK\n"
               "Otherwise reply with ONLY a <<<CODE>>> ... <<<END>>> block with the complete corrected "
               "file, changing only what is needed. Keep the spoken lines unchanged.")


# PM2_PROVIDER BEGIN
def call_openai_style(system, messages):
    """OpenAI-compatible chat call (OpenRouter by default). Same contract as call_gemini:
    messages = [{"role", "text", "images"?}], returns the reply text, sets LAST_MODEL."""
    global LAST_MODEL
    key = (os.environ.get("OPENROUTER_API_KEY") or "").strip()
    if not key:
        raise ModelUnavailable("OPENROUTER_API_KEY is not set", permanent=True)
    url = (os.environ.get("PM_OPENROUTER_URL") or "https://openrouter.ai/api/v1/chat/completions").strip()
    model = (os.environ.get("PM_OPENROUTER_MODEL") or "openrouter/free").strip()

    def build(with_images):
        msgs = [{"role": "system", "content": system}]
        for m in messages:
            imgs = m.get("images", []) if with_images else []
            text = m["text"]
            if not with_images and m.get("images"):
                text += ("\n\n(The frames could not be attached to this request. Reply OK unless you "
                         "already know of a defect.)")
            if imgs:
                content = [{"type": "text", "text": text}]
                for img in imgs:
                    content.append({"type": "image_url",
                                    "image_url": {"url": "data:image/jpeg;base64," + _b64(img)}})
            else:
                content = text
            role = "assistant" if m.get("role") in ("assistant", "model") else "user"
            msgs.append({"role": role, "content": content})
        return msgs

    headers = {"Authorization": "Bearer " + key, "X-Title": "shorts-studio prompt-mode"}
    body = {"model": model, "messages": build(True), "max_tokens": 32000, "temperature": 0.9}
    has_images = any(m.get("images") for m in messages)
    try:
        data = post_json(url, headers, body, timeout=400, attempts=2)
    except ModelUnavailable:
        raise
    except RuntimeError as e:
        if not has_images:
            raise
        log("openrouter: request with images failed (" + str(e)[:120] + "), retrying without images")
        body["messages"] = build(False)
        data = post_json(url, headers, body, timeout=400, attempts=2)
    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        raise ModelUnavailable("openrouter: unexpected response: " + str(data)[:200], permanent=False)
    if isinstance(content, list):
        content = "".join(p.get("text", "") for p in content if isinstance(p, dict))
    if not isinstance(content, str) or not content.strip():
        raise ModelUnavailable("openrouter: empty reply", permanent=False)
    LAST_MODEL = "openrouter:" + str(data.get("model") or model)
    log("openrouter: answered by " + LAST_MODEL)
    return content


def call_apinex(system, messages):
    """APInex (OpenAI-compatible) through the same code as call_openai_style."""
    global LAST_MODEL
    key = (os.environ.get("APINEX_API_KEY") or "").strip()
    if not key:
        raise ModelUnavailable("APINEX_API_KEY is not set", permanent=True)
    model = (os.environ.get("APINEX_MODEL") or "free/deepseek-v4-pro-0813").strip()
    names = ("OPENROUTER_API_KEY", "PM_OPENROUTER_URL", "PM_OPENROUTER_MODEL")
    saved = {k: os.environ.get(k) for k in names}
    os.environ["OPENROUTER_API_KEY"] = key
    os.environ["PM_OPENROUTER_URL"] = "https://api.apinex.bond/v1/chat/completions"
    os.environ["PM_OPENROUTER_MODEL"] = model
    try:
        out = call_openai_style(system, messages)
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    LAST_MODEL = "apinex:" + model
    return out


def call_with_fallback(primary):
    """Use the primary provider; if it is down or out of quota, try APInex (APINEX_API_KEY),
    then OpenRouter (OPENROUTER_API_KEY)."""
    def call(system, messages):
        try:
            return primary(system, messages)
        except RuntimeError as e:
            name = getattr(primary, "__name__", "primary")
            log("fallback: " + name + " failed (" + str(e)[:160].replace("\n", " ") + ")")
            if primary is not call_apinex and (os.environ.get("APINEX_API_KEY") or "").strip():
                log("fallback: trying APInex")
                try:
                    return call_apinex(system, messages)
                except RuntimeError as e2:
                    log("fallback: APInex failed (" + str(e2)[:160].replace("\n", " ") + ")")
            if not (os.environ.get("OPENROUTER_API_KEY") or "").strip():
                raise
            log("fallback: trying OpenRouter")
            return call_openai_style(system, messages)
    return call
# PM2_PROVIDER END

from pathlib import Path


def user_lines():
    d = os.environ.get("PM_VOICE_DIR")
    f = Path(d) / "lines.json" if d else None
    return json.loads(f.read_text()) if f and f.exists() else None


def user_voice_note():
    ls = user_lines()
    if not ls:
        return ""
    return ("\n\nThe narration is already recorded by the user. The LINES block must be exactly these "
            f"{len(ls)} rows, in this order, word for word, with one scene per row:\n" + "\n".join(ls))


def build_voice(lines, outdir, fps=30, voice=None, width=1080, height=1920):
    if not user_lines():
        return voice_first.build(lines, outdir, fps=fps, voice=voice, width=width, height=height)
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    for i in range(len(lines)):
        (outdir / f"raw{i}.mp3").write_bytes((Path(os.environ["PM_VOICE_DIR"]) / f"raw{i}.mp3").read_bytes())
    return voice_first.assemble(lines, outdir, fps, width, height)


def get_prompt():
    prompt = (os.environ.get("PM_PROMPT") or "").strip()
    global PROVIDER, RENDERER, MODE
    req = ROOT / "prompt-mode" / "request.json"
    if not prompt and req.exists():
        data = json.loads(req.read_text())
        prompt = (data.get("prompt") or "").strip()
        PROVIDER = (data.get("provider") or PROVIDER).lower()
        RENDERER = (data.get("renderer") or RENDERER).lower()
        MODE = (data.get("mode") or MODE).lower()
    if not prompt:
        raise SystemExit("no prompt given (PM_PROMPT or prompt-mode/request.json)")
    return prompt[:4000]


def main():
    OUT.mkdir(exist_ok=True)
    prompt = get_prompt() + user_voice_note()
    prompt, _sty = stylepack.pick(prompt, ROOT, recipes_active(), log)
    globals()["STYLE"] = _sty
    recipes_build.FORCED_PALETTE = _sty["palette"] if _sty else None
    if PROVIDER == "apinex" or ((os.environ.get("APINEX_PRIMARY") or "").strip() == "1"
                                and (os.environ.get("APINEX_API_KEY") or "").strip()):
        # APInex first; Gemini then OpenRouter if it fails
        def call(system, messages):
            try:
                return call_apinex(system, messages)
            except RuntimeError as e:
                log("apinex failed (" + str(e)[:160].replace("\n", " ") + "); using Gemini")
                return call_with_fallback(call_gemini)(system, messages)
    elif PROVIDER in ("openrouter", "openai"):
        call = call_openai_style
    else:
        call = call_with_fallback(call_claude if PROVIDER in ("claude", "anthropic") else call_gemini)
    global MODE
    if RENDERER == "remotion":
        MODE = "freeform"
    if recipes_active():
        sysfile = "system_prompt_recipes.md"
    else:
        sysfile = "system_prompt_hf.md" if RENDERER == "hyperframes" else "system_prompt.md"
    system = (HERE / sysfile).read_text()
    global SKETCH, REVIEW_FREEFORM, MAX_STILL
    SKETCH = RENDERER == "remotion" and want_sketch(prompt)
    if SKETCH:
        system = sketch_system(system)
        REVIEW_FREEFORM = SKETCH_REVIEW
        MAX_STILL = max(MAX_STILL, 3.0)
    if STYLE:
        system += "\n\n" + STYLE["addendum"]
    log(f"renderer={RENDERER} mode={MODE} provider={PROVIDER} rounds<={MAX_ROUNDS} review={REVIEW}")
    if RENDERER == "hyperframes":
        global _lint_ok
        ok, _lint_ok = recipes_preflight() if recipes_active() else hf_preflight()
        if not ok:
            log("FAILED: HyperFrames could not render a minimal test file on this runner "
                "(see log above). Run again with renderer=remotion to get a video now.")
            sys.exit(2)
    log("prompt: " + prompt[:300].replace("\n", " "))

    hints = ""
    if recipes_active():
        lib = library.load(os.environ.get("PM_LIB") or str(ROOT / "lib" / "index.json"))
        hints = library.format_hints(library.search(lib, prompt))
        log(f"art library: {len(lib)} entries, {hints.count(chr(10) + '- ')} hint(s) for this prompt")
    if os.environ.get("PM_CONTEXT"):
        hints += pathlib.Path(os.environ["PM_CONTEXT"]).read_text()
    elif RENDERER == "remotion" and not SKETCH:
        import director
        hints += director.brief(
            call, system, prompt, OUT, log)
    messages = [{"role": "user", "text": "Video prompt from the user:\n\n" + prompt + hints}]
    lines = title = timings = None
    if os.environ.get("PM_LINES"):    # long videos: the chapter plan fixes the narration
        lines = json.loads(pathlib.Path(os.environ["PM_LINES"]).read_text())
        title = os.environ.get("PM_TITLE") or lines[0][:60]
    good_code = None
    soft_code = None
    review_ok = False
    reviewed = reviewing = False
    rounds_used = 0

    for rnd in range(1, MAX_ROUNDS + 1):
        rounds_used = rnd
        globals()["_round"] = rnd
        log(f"--- round {rnd}/{MAX_ROUNDS}")
        reply = first_reply(call, system, messages) if rnd == 1 else call(system, messages)
        messages.append({"role": "assistant", "text": reply})
        (OUT / f"reply_{rnd}.txt").write_text(reply)

        if reviewing and re.match(r"\s*OK\b", reply, re.I):
            log("review: model accepted the frames")
            review_ok = True
            break

        parsed = parse_reply(reply)
        problems = []
        if lines is None:
            if not 3 <= len(parsed["lines"]) <= 10:
                problems.append("LINES block missing, or not 3 to 10 rows")
            else:
                lines = user_lines() or parsed["lines"]
                title = parsed["title"] or lines[0][:60]
        if not parsed["code"]:
            problems.append("CODE block missing or cut off (it must end with <<<END>>>)")

        if not problems:
            if timings is None:
                log("voice first: " + json.dumps(lines)[:400])
                timings = build_voice(lines, OUT / "voice", fps=30, voice=VOICE,
                                            width=1920 if SKETCH else 1080, height=1080 if SKETCH else 1920)
                write_timings(timings)
                log(f"timings: {timings['seconds']}s total, speech {timings['speech_seconds']}s, "
                    f"scenes(frames)={[s['dur'] for s in timings['scenes']]}")
            problems = check_code(parsed["code"], len(lines))
            if SKETCH and not problems and "<Sketch" not in parsed["code"]:
                problems = ["Every scene must be wrapped in <Sketch> from ./kit (dark-sketch style)."]
            if not problems:
                problems = try_render(parsed["code"], timings)
            if not problems:
                motion = check_motion(timings)
                if motion and recipes_active():
                    log("motion note (recipes keep everything moving; not sent back to the model): "
                        + motion[0].split(" Add")[0].split(" Something")[0])
                elif motion:
                    problems = motion
                    soft_code = parsed["code"]    # renders fine; only a still moment: usable as a last resort

        if problems:
            log("problems:\n" + "\n".join("  - " + p.splitlines()[0] for p in problems))
            if rnd == MAX_ROUNDS:
                break
            messages.append({"role": "user",
                             "text": fix_text("\n".join("- " + p for p in problems))})
            reviewing = False
            continue

        good_code = parsed["code"]
        if reviewing:
            log("review: corrected code is clean")
            review_ok = True
            break
        if REVIEW and not reviewed and rnd < MAX_ROUNDS:
            frames = extract_frames(timings)
            if frames:
                reviewed = reviewing = True
                messages.append({"role": "user", "text": review_text(), "images": frames})
                continue
        break

    used_soft = False
    if not good_code and soft_code and timings:
        good_code, used_soft = soft_code, True
        log("shipping the best version that rendered; it has a still moment the model could not fix")
    if not good_code or not timings:
        log("FAILED: no version passed the checks")
        sys.exit(1)

    log(f"final render ({RENDERER})")
    (OUT / ("storyboard.json" if recipes_active() else "index.html" if RENDERER == "hyperframes" else "Video.tsx")).write_text(good_code)
    video, out = final_render(good_code, timings)
    if not video:
        log("FAILED: final render\n" + tail(out))
        sys.exit(1)
    final = OUT / "final.mp4"
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video),
                        "-i", str(OUT / "voice" / "voice.wav"), "-map", "0:v", "-map", "1:a",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                        "-movflags", "+faststart", str(final)])
    if r.returncode != 0:
        log("FAILED: mux")
        sys.exit(1)
    if recipes_active() and os.environ.get("PM_LEARN", "auto") != "off" and review_ok and not used_soft:
        story_final, _ = get_story(good_code, len(lines))
        if story_final:
            entries = library.make_entries(story_final, lines, prompt)
            if entries:
                (OUT / "learn.json").write_text(json.dumps(entries))
                log(f"learn: {len(entries)} entr{'y' if len(entries) == 1 else 'ies'} queued for the art library")
    (OUT / "caption.txt").write_text((title or "") + f"\n[{RENDERER}/{MODE} | {LAST_MODEL or PROVIDER}]"
                                     + (" (has a still moment)" if used_soft else ""))
    (OUT / "summary.json").write_text(json.dumps({
        "title": title, "lines": lines, "provider": PROVIDER, "rounds": rounds_used,
        "renderer": RENDERER, "mode": MODE, "model": LAST_MODEL, "seconds": timings["seconds"]}, indent=2))
    log(f"done: {final} ({final.stat().st_size // 1024} KB, {timings['seconds']}s)")


if __name__ == "__main__":
    import longform
    if not os.environ.get("PM_LINES") and longform.TAG.match(get_prompt()):
        longform.main()
    else:
        main()
