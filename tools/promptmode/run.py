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

RM = ROOT / "remotion"
SRC = RM / "src" / "promptmode"
OUT = ROOT / "pm-out"
ENTRY = "src/promptmode/entry.tsx"
COMP = "PromptVideo"
MAX_ROUNDS = int(os.environ.get("PM_MAX_ROUNDS", "4"))
REVIEW = os.environ.get("PM_REVIEW", "1") == "1"
PROVIDER = (os.environ.get("PM_PROVIDER") or "gemini").strip().lower()
VOICE = os.environ.get("PM_VOICE", "en-US-AndrewNeural")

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


def call_gemini(system, messages):
    """Try models in order. Refused models are skipped for the whole run; busy ones are retried
    after one more pass. The last model that worked is tried first next time."""
    global _cands, _idx
    if _cands is None:
        _cands = gemini_candidates()
        log("gemini models to try, in order: " + ", ".join(_cands))
    last = None
    for pass_no in range(2):
        order = _cands[_idx:] + _cands[:_idx]
        for model in order:
            if model in _dead:
                continue
            try:
                text = _gemini_once(model, system, messages)
                _idx = _cands.index(model)
                log(f"model used: {model}")
                return text
            except ModelUnavailable as e:
                last = e
                log(f"{model} {'refused' if e.permanent else 'busy'}: {str(e)[:140]}")
                if e.permanent:
                    _dead.add(model)
        if pass_no == 0 and any(m not in _dead for m in _cands):
            log("every usable model was busy; waiting 60s, then one more pass")
            time.sleep(60)
    raise RuntimeError("no Gemini model answered: " + str(last)[:200])


def call_claude(system, messages):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError("provider 'claude' needs the ANTHROPIC_API_KEY secret")
    model = os.environ.get("PM_CLAUDE_MODEL", "claude-sonnet-5-5")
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
    if code is None:  # model skipped the markers but gave a fenced block
        blocks = [b for b in re.findall(r"```(?:tsx|typescript|ts|jsx)?[ \t]*\n(.*?)```", text, re.S)
                  if "export" in b]
        code = max(blocks, key=len) if blocks else None
    if code:
        code = re.sub(r"^```[a-zA-Z]*[ \t]*\n", "", code)
        code = re.sub(r"\n```\s*$", "", code).strip() + "\n"
    raw_lines = grab("LINES") or ""
    lines = [re.sub(r"^\s*(?:\d+[.)]|[-*\u2022])\s*", "", ln).strip()
             for ln in raw_lines.splitlines() if ln.strip()]
    return {"title": (grab("TITLE") or "").strip()[:80], "lines": lines, "code": code}


BANNED = [
    (r"\bfetch\s*\(", "fetch()"), (r"XMLHttpRequest", "XMLHttpRequest"), (r"WebSocket", "WebSocket"),
    (r"staticFile\s*\(", "staticFile()"), (r"<Img\b", "<Img>"),
    (r"<(Audio|OffthreadVideo)\b", "<Audio>/<OffthreadVideo>"),
    (r"\brequire\s*\(", "require()"), (r"\bimport\s*\(", "dynamic import()"),
    (r"\beval\s*\(", "eval()"), (r"new\s+Function\b", "new Function"),
    (r"\bprocess\.", "process.*"), (r"child_process", "child_process"),
    (r"localStorage|sessionStorage|document\.cookie", "browser storage"),
    (r"Math\.random", "Math.random (use random('seed') from remotion)"),
    (r"Date\.now|new\s+Date\s*\(", "Date"),
]


def check_code(code):
    errs = []
    if len(code) > 90_000:
        errs.append("file is too large (over 90 KB); simplify")
    for mod in re.findall(r"(?:from|import)\s*['\"]([^'\"]+)['\"]", code):
        ok = mod in ("react", "remotion") or re.fullmatch(r"@remotion/google-fonts/[A-Za-z0-9]+", mod)
        if not ok:
            errs.append(f"import not allowed: '{mod}' (only react, remotion, @remotion/google-fonts/<Font>)")
    if not re.search(r"export\s+(const|function)\s+Video\b", code):
        errs.append("missing `export const Video` (or `export function Video`)")
    if "scenes" not in code:
        errs.append("code never uses the `scenes` prop; timing must come from it")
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
        if not url.startswith("http://www.w3.org/"):
            errs.append(f"URL in code not allowed: {url[:60]}")
    for m in re.finditer(r"interpolate\s*\(\s*[^,]+,\s*\[([^\]]+)\]", code):
        try:
            nums = [float(x.strip()) for x in m.group(1).split(",")]
        except ValueError:
            continue
        if any(b <= a for a, b in zip(nums, nums[1:])):
            errs.append(f"interpolate input range must be strictly increasing: [{m.group(1).strip()}]")
    return errs


# ----------------------------------------------------------------- rendering
def run(cmd, cwd, timeout):
    try:
        p = subprocess.run(cmd, cwd=str(cwd), env=SAFE_ENV, capture_output=True,
                           text=True, timeout=timeout)
        return p.returncode, (p.stdout or "") + "\n" + (p.stderr or "")
    except subprocess.TimeoutExpired:
        return 124, f"timed out after {timeout}s"


def tail(text, n=2800):
    text = text.strip()
    return text if len(text) <= n else "...\n" + text[-n:]


def write_timings(t):
    SRC.mkdir(parents=True, exist_ok=True)
    (SRC / "timings.ts").write_text(
        "// generated by tools/promptmode/run.py\nexport const timings: any = "
        + json.dumps({k: t[k] for k in ("fps", "width", "height", "total", "scenes")}, indent=2) + ";\n")


def try_render(code):
    (SRC / "Video.tsx").write_text(code)
    preview = OUT / "preview.mp4"
    preview.unlink(missing_ok=True)
    rc, out = run(["npx", "remotion", "render", ENTRY, COMP, str(preview), "--scale=0.35",
                   "--crf=32", "--concurrency=2", "--log=warn"], RM, 900)
    if rc != 0 or not preview.exists():
        return ["The render failed. Tail of the render log:\n" + tail(out)]
    return []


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
                "Something must keep moving through the whole spoken line: endless drift, rotation, "
                "pulsing or flowing elements driven by sin/cos of the frame, or the hero object "
                "progressing. Entrance springs that finish early do not count.")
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


FIX_TEXT = ("Your code failed these checks:\n{problems}\n\nReturn ONLY a <<<CODE>>> ... <<<END>>> block "
            "with the complete corrected file. Keep the spoken lines unchanged; do not output LINES.")

REVIEW_TEXT = ("These are frames from your rendered video, in order: for each scene, a frame at 25% and at "
               "75% of the scene (scene 1 first). The picture is portrait 1080x1920.\n"
               "Check against the hard bans and the quality rules: does any scene look like a UI card, "
               "panel or dashboard? Are there kicker labels, tags, pills, a title, or a printed sentence "
               "of the spoken line? Is the hero object missing, small (under 55% of the width) or "
               "replaced by a different diagram in some scene? Is text clipped, overlapping or small? "
               "Are there empty or nearly empty frames, low contrast, colours outside your palette, or a "
               "scene that does not show what its line says?\n"
               "If everything is fine, reply with exactly: OK\n"
               "Otherwise reply with ONLY a <<<CODE>>> ... <<<END>>> block with the complete corrected "
               "file, changing only what is needed. Keep the spoken lines unchanged.")


def get_prompt():
    prompt = (os.environ.get("PM_PROMPT") or "").strip()
    global PROVIDER
    req = ROOT / "prompt-mode" / "request.json"
    if not prompt and req.exists():
        data = json.loads(req.read_text())
        prompt = (data.get("prompt") or "").strip()
        PROVIDER = (data.get("provider") or PROVIDER).lower()
    if not prompt:
        raise SystemExit("no prompt given (PM_PROMPT or prompt-mode/request.json)")
    return prompt[:4000]


def main():
    OUT.mkdir(exist_ok=True)
    prompt = get_prompt()
    call = call_claude if PROVIDER in ("claude", "anthropic") else call_gemini
    system = (HERE / "system_prompt.md").read_text()
    log(f"provider={PROVIDER} rounds<={MAX_ROUNDS} review={REVIEW}")
    log("prompt: " + prompt[:300].replace("\n", " "))

    messages = [{"role": "user", "text": "Video prompt from the user:\n\n" + prompt}]
    lines = title = timings = None
    good_code = None
    reviewed = reviewing = False
    rounds_used = 0

    for rnd in range(1, MAX_ROUNDS + 1):
        rounds_used = rnd
        log(f"--- round {rnd}/{MAX_ROUNDS}")
        reply = call(system, messages)
        messages.append({"role": "assistant", "text": reply})
        (OUT / f"reply_{rnd}.txt").write_text(reply)

        if reviewing and re.match(r"\s*OK\b", reply, re.I):
            log("review: model accepted the frames")
            break

        parsed = parse_reply(reply)
        problems = []
        if lines is None:
            if not 3 <= len(parsed["lines"]) <= 10:
                problems.append("LINES block missing, or not 3 to 10 rows")
            else:
                lines = parsed["lines"]
                title = parsed["title"] or lines[0][:60]
        if not parsed["code"]:
            problems.append("CODE block missing or cut off (it must end with <<<END>>>)")

        if not problems:
            if timings is None:
                log("voice first: " + json.dumps(lines)[:400])
                timings = voice_first.build(lines, OUT / "voice", fps=30, voice=VOICE)
                write_timings(timings)
                log(f"timings: {timings['seconds']}s total, speech {timings['speech_seconds']}s, "
                    f"scenes(frames)={[s['dur'] for s in timings['scenes']]}")
            problems = check_code(parsed["code"])
            if not problems:
                problems = try_render(parsed["code"])
            if not problems:
                problems = check_motion(timings)

        if problems:
            log("problems:\n" + "\n".join("  - " + p.splitlines()[0] for p in problems))
            if rnd == MAX_ROUNDS:
                break
            messages.append({"role": "user",
                             "text": FIX_TEXT.format(problems="\n".join("- " + p for p in problems))})
            reviewing = False
            continue

        good_code = parsed["code"]
        if reviewing:
            log("review: corrected code is clean")
            break
        if REVIEW and not reviewed and rnd < MAX_ROUNDS:
            frames = extract_frames(timings)
            if frames:
                reviewed = reviewing = True
                messages.append({"role": "user", "text": REVIEW_TEXT, "images": frames})
                continue
        break

    if not good_code or not timings:
        log("FAILED: no version of the code passed the checks")
        sys.exit(1)

    log("final render")
    (SRC / "Video.tsx").write_text(good_code)
    (OUT / "Video.tsx").write_text(good_code)
    video = OUT / "video.mp4"
    rc, out = run(["npx", "remotion", "render", ENTRY, COMP, str(video), "--codec=h264",
                   "--crf=22", "--concurrency=2", "--log=warn"], RM, 1800)
    if rc != 0 or not video.exists():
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
    (OUT / "caption.txt").write_text(title or "")
    (OUT / "summary.json").write_text(json.dumps({
        "title": title, "lines": lines, "provider": PROVIDER, "rounds": rounds_used,
        "renderer": "Remotion (prompt mode)", "seconds": timings["seconds"]}, indent=2))
    log(f"done: {final} ({final.stat().st_size // 1024} KB, {timings['seconds']}s)")


if __name__ == "__main__":
    main()
