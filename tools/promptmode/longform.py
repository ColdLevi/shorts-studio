"""Long videos. A prompt starting with "long:" or "long 3:" (minutes) is planned as
chapters. Each chapter goes through the normal run.py loop in its own folder, then
the chapter videos are joined into pm-out/final.mp4."""
import json
import os
import re
import subprocess
import sys

import run as R

TAG = re.compile(r"^\s*long(?:\s+(\d+))?\s*:\s*", re.I)
MAX_MINUTES = 5          # one job renders chapters one after another
WPM = 150                # rough speaking speed of the voice
TG_LIMIT = 49_000_000    # Telegram bots cannot upload more than 50 MB

PLAN = """You are the director of a long vertical video made in chapters.
Think about THIS topic; do not reuse a house style. Keep anything the user
specified exactly (script wording, order, design directions).
Reply with JSON only:
{"title": "...", "style": "colour hex codes, type, the world and its light, motion language; no big centred hero for journeys",
 "chapters": [{"name": "...", "lines": ["spoken sentence", "..."],
               "visuals": "scene by scene: what we see, how it moves, where 3D truly helps"}]}
Rules: %d to %d words of narration in total. 2 to 10 chapters. Each chapter has
4 to 8 lines of 8 to 24 plain spoken words. The story must flow across chapters
without repeating itself. Each chapter gets its own visual ideas.
Only ask for what the builder's rules below allow."""


def read_plan(text, min_words):
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("no JSON object in the reply")
    plan = json.loads(m.group(0))
    chapters = plan.get("chapters")
    if not isinstance(chapters, list) or not 2 <= len(chapters) <= 10:
        raise ValueError("need 2 to 10 chapters")
    words = 0
    for n, ch in enumerate(chapters, 1):
        lines = ch.get("lines")
        if (not isinstance(lines, list) or not 4 <= len(lines) <= 8
                or not all(isinstance(x, str) and x.strip() for x in lines)):
            raise ValueError(f"chapter {n} needs 4 to 8 spoken lines")
        words += sum(len(x.split()) for x in lines)
    if words < min_words * 0.9:
        raise ValueError(f"only {words} words of narration; need at least {min_words}")
    return plan


def make_plan(call, prompt, minutes):
    low = WPM * (minutes or 2)
    high = WPM * (minutes or 4) + 100
    rules = (R.HERE / "system_prompt.md").read_text()
    system = PLAN % (low, high) + "\n\nBUILDER'S RULES (reference only, ignore their reply format):\n" + rules
    messages = [{"role": "user", "text": prompt}]
    for attempt in range(3):
        reply = call(system, messages)
        try:
            return read_plan(reply, low)
        except ValueError as e:
            R.log(f"plan rejected: {e}")
            messages += [{"role": "assistant", "text": reply},
                         {"role": "user", "text": f"Fix this and send the whole JSON again: {e}"}]
    raise SystemExit("could not get a usable chapter plan")


def context(plan, i, first_code):
    ch = plan["chapters"][i]
    text = (f"\n\nThis is chapter {i + 1} of {len(plan['chapters'])} of one video titled "
            f"\"{plan.get('title', '')}\".\nShared style (follow exactly): {plan.get('style', '')}\n"
            f"This chapter's visuals: {ch.get('visuals', '')}\n"
            "Use these spoken lines, unchanged, one scene each:\n" + "\n".join(ch["lines"]))
    if i:
        text += "\nDo not add an intro: continue the story."
    if i < len(plan["chapters"]) - 1:
        text += "\nDo not wrap up or say goodbye."
    if first_code:
        text += ("\n\nChapter 1's code, so colours, fonts, light and the world look the same. Use the same <Look mood> as chapter 1 unless the time of day truly changes. Do not copy its layout of one big centred subject: keep the subject small and move the camera; build every place from the kit scenery (Terrain, Forest, Meadow, Snowfall). "
                 "Do not reuse its scene ideas:\n" + first_code[:30000])
    return text


def make_chapter(plan, i, prompt, first_code):
    folder = R.ROOT / "pm-out" / f"ch{i + 1}"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "lines.json").write_text(json.dumps(plan["chapters"][i]["lines"]))
    (folder / "context.txt").write_text(context(plan, i, first_code))
    env = dict(os.environ, PM_PROMPT=prompt, PM_OUT=str(folder), PM_RENDERER="remotion",
               PM_LINES=str(folder / "lines.json"), PM_CONTEXT=str(folder / "context.txt"),
               PM_TITLE=plan.get("title", "")[:60])
    for attempt in (1, 2):
        R.log(f"=== chapter {i + 1}/{len(plan['chapters'])}, attempt {attempt}")
        (folder / "final.mp4").unlink(missing_ok=True)
        rc = subprocess.call([sys.executable, str(R.HERE / "run.py")], env=env)
        if rc == 0 and (folder / "final.mp4").exists():
            return folder
    raise SystemExit(f"chapter {i + 1} failed twice; see the log above")


def join(folders, out):
    listing = out / "chapters.txt"
    listing.write_text("".join(f"file '{f / 'final.mp4'}'\n" for f in folders))
    final = out / "final.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", str(listing), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", str(final)], check=True)
    seconds = float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(final)]))
    if final.stat().st_size > TG_LIMIT:
        R.log("video is over Telegram's limit; compressing")
        rate = int(TG_LIMIT * 8 * 0.9 / seconds) - 128_000
        small = out / "small.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(final), "-c:v", "libx264",
                        "-preset", "veryfast", "-b:v", str(rate), "-maxrate", str(rate),
                        "-bufsize", str(rate * 2), "-c:a", "aac", "-b:a", "128k",
                        "-movflags", "+faststart", str(small)], check=True)
        small.replace(final)
    return final, seconds


def main():
    raw = R.get_prompt()
    m = TAG.match(raw)
    minutes = min(MAX_MINUTES, max(2, int(m.group(1)))) if m.group(1) else None
    prompt = raw[m.end():]
    if R.PROVIDER in ("openrouter", "openai"):
        call = R.call_openai_style
    else:
        call = R.call_with_fallback(R.call_claude if R.PROVIDER in ("claude", "anthropic") else R.call_gemini)
    out = R.ROOT / "pm-out"
    out.mkdir(exist_ok=True)
    plan = make_plan(call, prompt, minutes)
    (out / "plan.json").write_text(json.dumps(plan, indent=2))
    R.log("chapter plan:\n" + json.dumps(plan, indent=2))
    folders, first_code = [], ""
    for i in range(len(plan["chapters"])):
        folders.append(make_chapter(plan, i, prompt, first_code))
        if i == 0:
            first_code = (folders[0] / "Video.tsx").read_text()
    final, seconds = join(folders, out)
    (out / "caption.txt").write_text(f"{plan.get('title', '')}\n[long | {len(folders)} chapters]")
    R.log(f"done: {final} ({final.stat().st_size // 1024} KB, {seconds:.0f}s)")
