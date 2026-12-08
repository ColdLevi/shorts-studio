"""Selectable style packs for recipe mode. Off by default: with no style chosen nothing changes.
Choose one with PM_STYLE=paper-noir, "style" in prompt-mode/request.json, or by starting the
prompt with  style: paper-noir  (that line is removed before the model sees the prompt)."""
import json
import os
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent
PREFIX = re.compile(r"^\s*style\s*[:=]\s*([a-z0-9-]+)[ \t]*[,;.\-]*[ \t]*\n?", re.I)


def _load(sid):
    d = HERE / "styles" / sid
    card = d / (sid + ".json")
    add = d / "addendum.md"
    if not card.exists() or not add.exists():
        return None
    t = json.loads(card.read_text())["tokens"]
    return {"id": sid,
            "palette": {"ink": t["ink"], "soft": t["warmgray"], "paper": t["paper"], "accent": t["amber"]},
            "addendum": add.read_text().strip()}


def pick(prompt, root, active=True, log=print):
    """Returns (prompt_without_style_line, style_or_None)."""
    sid = (os.environ.get("PM_STYLE") or "").strip().lower()
    m = PREFIX.match(prompt)
    if m:
        sid = sid or m.group(1).lower()
        prompt = prompt[m.end():].strip()
    if not sid:
        req = pathlib.Path(root) / "prompt-mode" / "request.json"
        if req.exists():
            try:
                sid = str(json.loads(req.read_text()).get("style") or "").strip().lower()
            except Exception:  # noqa: BLE001
                sid = ""
    if not sid or sid in ("none", "default", "off"):
        return prompt, None
    if not active:
        log(f"style '{sid}' ignored: styles work in recipes mode only")
        return prompt, None
    st = _load(sid)
    if not st:
        log(f"style '{sid}' not found; using the default look")
        return prompt, None
    log(f"style: {sid} (palette locked)")
    return prompt, st
