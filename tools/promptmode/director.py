import json, os, re, sys
from pathlib import Path

HERE = Path(__file__).parent
GEN = HERE.resolve().parents[1] / "media" / "gen"     # Remotion serves ../media, so photos go here


def _photos(text, log):
    """Make the photos the director asked for. Returns the text to add for the builder (empty if none)."""
    if (os.environ.get("PM_PHOTOS") or "").strip().lower() == "off":
        return ""
    m = re.search(r"^PHOTOS:\s*(\[.*\])\s*$", text, re.M)
    if not m:
        return ""
    try:
        items = json.loads(m.group(1))
    except Exception:
        log("photos: could not read the PHOTOS line")
        return ""
    clean = []
    for i in items if isinstance(items, list) else []:
        if isinstance(i, dict) and re.fullmatch(r"[a-z0-9]{2,24}", str(i.get("id", ""))) and str(i.get("prompt", "")).strip():
            clean.append({"id": i["id"], "prompt": str(i["prompt"]).strip()[:300]})
    clean = clean[:6]
    if not clean:
        return ""
    try:
        sys.path.insert(0, str(HERE))
        import photos
    except Exception as e:
        log(f"photos skipped: {e!r}")
        return ""
    ready = []
    for it in clean:
        try:
            photos.make(GEN, it["id"], it["prompt"])
            ready.append(it)
            log(f"photo ready: {it['id']}")
        except Exception as e:
            log(f"photo {it['id']} failed: {e!r}")
    if not ready:
        return ""
    return ("\n\nPhotos ready (real photographs with depth maps; use each with <DepthPhoto id=\"...\" /> as the "
            "background of the scene it fits):\n" + "\n".join(f"- {i['id']}: {i['prompt']}" for i in ready))


def brief(call, rules, prompt, out, log):
    try:
        system = ((HERE / "director.md").read_text()
            + "\n\nBUILDER'S RULES (reference only, "
            + "ignore their reply format):\n" + rules)
        text = call(system,
            [{"role": "user", "text": prompt}]).strip()
        out.mkdir(parents=True, exist_ok=True)
        (out / "brief.txt").write_text(text)
        log("director brief:\n" + text)
        extra = ""
        try:
            extra = _photos(text, log)
        except Exception as e:
            log(f"photos skipped: {e!r}")
        shown = re.sub(r"^PHOTOS:.*$", "", text, flags=re.M).strip()
        return ("\n\nDirector's brief (the user's prompt "
            "above wins on any conflict):\n" + shown + extra)
    except Exception as e:
        log(f"director brief skipped: {e!r}")
        return ""
