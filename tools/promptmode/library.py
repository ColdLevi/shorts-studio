"""The art library: what the system has learned. Verified drawings and icon choices from earlier
videos, retrieved by keyword and shown to the model as examples. Plain JSON, easy to edit or prune."""
import json
import pathlib
import re
import time

STOP = set("""a an the and or but if then than that this these those to of in on at by for from with without into over
under is are was were be been being it its you your yours we our they their he she his her i me my not no yes do does
did done can could should would will just very so as about how why what when where who which while all any each more
most some such only own same too also there here up down out off again once ever never always actually really""".split())


def tokens(text):
    out = []
    for w in re.findall(r"[a-z][a-z0-9]{2,19}", str(text).lower()):
        if w not in STOP and w not in out:
            out.append(w)
    return out


def load(path):
    try:
        data = json.loads(pathlib.Path(path).read_text())
        return data if isinstance(data, list) else []
    except Exception:  # noqa: BLE001
        return []


def search(entries, text, k=4):
    want = set(tokens(text))
    scored = []
    for e in entries:
        tags = set(e.get("tags", []))
        score = len(want & tags) + 0.1 * min(e.get("uses", 0), 10)
        if score >= 1:
            scored.append((score, e))
    scored.sort(key=lambda x: -x[0])
    return [e for _, e in scored[:k]]


def format_hints(entries):
    if not entries:
        return ""
    lines = ["\n\nWhat worked in earlier videos (reuse it when it fits, never because it is there):"]
    for e in entries:
        if e["kind"] == "icon":
            lines.append(f'- icon query "{e["query"]}" resolved to {e["icon"]} (tags: {", ".join(e["tags"][:6])})')
        else:
            lines.append(f'- a drawn svg for "{" ".join(e["tags"][:5])}" you may copy and adapt:\n  {e["svg"]}')
    return "\n".join(lines)


def make_entries(story, lines, prompt):
    """Entries worth remembering from a finished, checked video."""
    base = tokens(prompt)
    out = []
    for i, s in enumerate(story["scenes"]):
        src = s.get("artSrc")
        if not src:
            continue
        tags = (tokens(lines[i]) + [t for t in base if t not in tokens(lines[i])])[:10]
        if src == "icon":
            out.append({"kind": "icon", "query": s.get("artQuery"), "icon": s.get("artIcon"), "tags": tags})
        elif src == "drawn":
            out.append({"kind": "svg", "svg": s["artSvg"], "tags": tags})
    return out


def merge(entries, new, cap=400):
    seen = {(e["kind"], e.get("query") or e.get("svg")): e for e in entries}
    for n in new:
        key = (n["kind"], n.get("query") or n.get("svg"))
        if key in seen:
            seen[key]["uses"] = seen[key].get("uses", 0) + 1
            seen[key]["tags"] = list(dict.fromkeys(seen[key]["tags"] + n["tags"]))[:14]
        else:
            n["uses"] = 1
            n["added"] = int(time.time())
            seen[key] = n
    merged = list(seen.values())
    merged.sort(key=lambda e: (-e.get("uses", 0), -e.get("added", 0)))
    return merged[:cap]
