"""Grounded, varied graphic selection for code-first beats.

Picks a code-drawn graphic from what a beat's narration actually says (numbers, quoted
commands, clauses, keywords) and builds its spec from those same words - no hardcoded
"token bucket" demo content. Weights are randomised per render and types already used in
the video are penalised, so two renders of the same script never look the same.

    pick_graphic(narration, beat_index, topic) -> dict (a Graphic spec)
"""
from __future__ import annotations

import hashlib
import os
import random
import re
import time

from collage import (
    build_collage,
    extract_numbers,
    keywords,
    _clauses,
    _clean,
    _icon_for,
    _trim,
    _words,
)

_HISTORY: list[str] = []

_ICON_STRIP = {"the", "and", "for", "with", "from", "that", "this", "your", "our", "into", "how", "why", "what"}


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _short(text: str, maxlen: int = 30) -> str:
    text = _trim(text, maxlen)
    return text[:1].upper() + text[1:] if text else text


def _clip(text: str, maxlen: int = 30) -> str:
    """Cut at a word boundary without an ellipsis (for tight boxes like flow steps)."""
    text = _clean(text)
    if len(text) <= maxlen:
        return text[:1].upper() + text[1:] if text else text
    cut = text[:maxlen].rsplit(" ", 1)[0].rstrip(" ,:;-—–")
    if len(cut) < max(8, maxlen // 2):
        cut = text[:maxlen].rstrip(" ,:;-—–")
    return cut[:1].upper() + cut[1:] if cut else cut


def _title_case(text: str) -> str:
    t = _clean(text)
    if not t:
        return ""
    return t[:1].upper() + t[1:]


def _families(nums: list[dict]) -> list[list[dict]]:
    groups: dict[str, list[dict]] = {}
    for n in nums:
        groups.setdefault(n["family"], []).append(n)
    return sorted(groups.values(), key=len, reverse=True)


def _unique_by_label(nums: list[dict]) -> list[dict]:
    seen: set[str] = set()
    out: list[dict] = []
    for n in nums:
        key = _clean(n["label"]).lower()
        if key in seen:
            continue
        seen.add(key)
        out.append(n)
    return out


def _has_ticks(narration: str) -> list[str]:
    return [t.strip() for t in re.findall(r"`([^`]{2,64})`", str(narration or "")) if t.strip()]


def _time_cues(lower: str) -> bool:
    return any(re.search(r"(?<![a-z])" + w + r"(?![a-z])", lower) for w in (
        "first", "then", "next", "after", "before", "finally", "when", "until", "once",
        "step", "steps", "stage", "stages", "starts", "begins", "ends", "eventually",
    ))


def _compare_cues(lower: str) -> bool:
    return any(w in lower for w in (" vs ", " versus ", " compared", " instead of", " rather than",
                                    " better than", " worse than", " while ", " whereas "))


def _myth_cues(lower: str) -> bool:
    return any(w in lower for w in ("myth", "misconception", "people think", "everyone thinks",
                                    "assume", "assumes", "it's wrong", "is wrong", "actually", "in reality",
                                    "not true", "common mistake"))


# ---------------------------------------------------------------------------
# builders: each returns a spec or None when the narration does not support it
# ---------------------------------------------------------------------------

def _b_terminal(f, narration, topic, beat_index, rng):
    ticks = f["ticks"]
    if not ticks:
        return None
    title = _trim(topic, 26).lower() if topic else "terminal"
    lines = []
    first = ticks[0]
    lines.append({"text": _trim(first if first.startswith("$") else "$ " + first, 46), "kind": "cmd"})
    for t in ticks[1:3]:
        lines.append({"text": _trim(t, 46), "kind": "out" if not t.startswith("$") else "cmd"})
    if f["clauses"]:
        lines.append({"text": _trim(f["clauses"][0], 46), "kind": "out"})
    lines.append({"text": "✓ done", "kind": "ok"})
    return {"type": "terminal", "title": title, "lines": lines[:5]}


def _b_counter(f, narration, topic, beat_index, rng):
    nums = f["nums"]
    if not nums:
        return None
    top = max(nums, key=lambda n: abs(n["value"]))
    label = _title_case(top["label"])
    if len(label) > 30:
        # long clause labels wrap badly under the huge number: use the topic or a tight clip
        label = _clip(_title_case(topic), 28) if topic else _clip(label, 28)
    return {
        "type": "counter", "value": top["value"],
        "prefix": top.get("prefix", ""), "suffix": top.get("suffix", ""),
        "decimals": top.get("decimals", 0), "label": label,
    }


def _b_stats(f, narration, topic, beat_index, rng):
    picks = _unique_by_label(sorted(f["nums"], key=lambda n: -abs(n["value"])))
    picks = picks[:3]
    if len(picks) < 2:
        return None
    return {
        "type": "stats", "title": _trim(topic, 32) or "By the numbers",
        "items": [{"value": n["value"], "label": _clip(_title_case(n["label"]), 24),
                   "prefix": n.get("prefix", ""), "suffix": n.get("suffix", "")} for n in picks],
    }


def _bars_fact(f):
    if len(f["nums"]) < 2:
        return None
    for fam in _families(f["nums"]):
        if len(fam) < 2:
            continue
        items = [{"label": _clip(_title_case(n["label"]), 24), "value": abs(n["value"])} for n in _unique_by_label(fam)[:4]]
        if len(items) >= 2:
            suffix = next((n.get("suffix", "") for n in fam if n.get("suffix")), "")
            return items, suffix
    return None


def _b_bars(f, narration, topic, beat_index, rng):
    fact = _bars_fact(f)
    if not fact:
        return None
    items, suffix = fact
    suffix = suffix.strip()
    return {
        "type": "bars", "title": _trim(topic, 30) or "Side by side",
        "suffix": (" " + suffix) if suffix and suffix != "%" else suffix,
        "items": items, "highlight": 0,
    }


def _line_fact(f):
    for fam in _families(f["nums"]):
        uniq = _unique_by_label(fam)
        vals = [abs(n["value"]) for n in uniq]
        if len(vals) >= 2 and len(set(vals)) >= 2:
            return vals
    return None


def _b_line(f, narration, topic, beat_index, rng):
    vals = _line_fact(f)
    if not vals:
        return None
    return {
        "type": "line", "title": _trim(topic, 32) or "The trend",
        "series": [{"label": _title_case(topic) if topic else "Value", "values": vals[:12]}],
        "x_labels": [str(i + 1) for i in range(min(12, len(vals)))],
    }


def _b_percent(f, narration, topic, beat_index, rng):
    pcts = [n for n in f["nums"] if n.get("suffix") == "%" and 0 <= n["value"] <= 100]
    if not pcts:
        return None
    top = max(pcts, key=lambda n: abs(n["value"]))
    return {"type": "percent", "value": top["value"], "label": _title_case(top["label"])}


def _b_pie(f, narration, topic, beat_index, rng):
    if len(f["nums"]) < 2:
        return None
    for fam in _families(f["nums"]):
        items = [{"label": _title_case(n["label"]), "value": abs(n["value"])}
                 for n in _unique_by_label(fam)[:4] if abs(n["value"]) > 0]
        if len(items) >= 2:
            suffix = next((n.get("suffix", "").strip() for n in fam if n.get("suffix", "").strip()), "")
            return {"type": "pie", "title": _trim(topic, 30) or "Breakdown",
                    "suffix": suffix if suffix != "%" else "%", "items": items}
    return None


def _versus_fact(f, lower):
    if not (_compare_cues(lower) or len(f["clauses"]) >= 2):
        return None
    for fam in _families(f["nums"]):
        uniq = _unique_by_label(fam)
        if len(uniq) >= 2:
            a, b = uniq[0], uniq[1]
            return ({"label": _clip(_title_case(a["label"]), 20), "value": abs(a["value"])},
                    {"label": _clip(_title_case(b["label"]), 20), "value": abs(b["value"])})
    if _compare_cues(lower) and len(f["clauses"]) >= 2:
        a = _short(f["clauses"][0], 26)
        b = _short(f["clauses"][1], 26)
        if a.lower() != b.lower():
            return ({"label": a}, {"label": b})
    return None


def _b_versus(f, narration, topic, beat_index, rng):
    fact = _versus_fact(f, narration.lower())
    if not fact:
        return None
    left, right = fact
    return {"type": "versus", "title": _trim(topic, 30) or "Compare", "left": left, "right": right}


def _timeline_fact(f, lower):
    if len(f["clauses"]) < 2 or not _time_cues(lower):
        return None
    return [{"date": "%02d" % (i + 1), "label": _clip(c, 40)} for i, c in enumerate(f["clauses"][:4])]


def _b_timeline(f, narration, topic, beat_index, rng):
    events = _timeline_fact(f, narration.lower())
    if not events:
        return None
    return {"type": "timeline", "title": _trim(topic, 32) or "How it unfolds", "events": events}


def _flow_fact(f):
    if len(f["clauses"]) < 2:
        return None
    steps = []
    for c in f["clauses"][:4]:
        s = _clip(c, 28)
        if s and s.lower() not in {x.lower() for x in steps}:
            steps.append(s)
    return steps if len(steps) >= 2 else None


def _b_flow(f, narration, topic, beat_index, rng):
    steps = _flow_fact(f)
    if not steps:
        return None
    return {"type": "flow", "title": _trim(topic, 32) or "The process", "steps": steps}


def _b_list(f, narration, topic, beat_index, rng):
    if len(f["clauses"]) < 2:
        return None
    items = []
    for c in f["clauses"][:4]:
        s = _clip(c, 36)
        if s and s.lower() not in {x.lower() for x in items}:
            items.append(s)
    if len(items) < 2:
        return None
    return {"type": "list", "title": _trim(topic, 32) or "Key points", "items": items}


def _b_quote(f, narration, topic, beat_index, rng):
    clauses = [c for c in f["clauses"] if len(c) >= 12]
    if not clauses:
        return None
    best = max(clauses[:5], key=lambda p: min(len(p), 88))
    return {"type": "quote", "text": _trim(best, 120), "by": _clip(_title_case(topic), 26) or "The key idea"}


def _b_title(f, narration, topic, beat_index, rng):
    kws = f["kw"]
    text = _trim(topic, 40) if topic else " ".join(k.title() for k in kws[:3])
    if not text:
        return None
    sub = _short(f["clauses"][0], 52) if f["clauses"] else ""
    return {"type": "title", "text": _title_case(text), "sub": sub}


def _b_kinetic(f, narration, topic, beat_index, rng):
    kws = [k for k in f["kw"] if len(k) <= 12 and k not in _ICON_STRIP]
    if len(kws) < 2:
        return None
    return {"type": "kinetic", "words": [k.upper() for k in kws[:3]]}


def _b_icons(f, narration, topic, beat_index, rng):
    kws = [k for k in f["kw"] if len(k) >= 3 and k not in _ICON_STRIP]
    items = []
    seen = set()
    for k in kws:
        if k in seen:
            continue
        seen.add(k)
        items.append({"icon": _icon_for(k), "label": _clip(_title_case(k), 16)})
    if len(items) < 2:
        return None
    return {"type": "icons", "title": _trim(topic, 32) or "Key pieces", "items": items[:4]}


def _b_myth(f, narration, topic, beat_index, rng):
    if len(f["clauses"]) < 2:
        return None
    myth = _trim(f["clauses"][0], 76)
    fact = _trim(f["clauses"][1], 76)
    if not myth or not fact or myth.lower() == fact.lower():
        return None
    return {"type": "myth", "myth": myth, "fact": fact}


def _b_collage(f, narration, topic, beat_index, rng):
    return build_collage(narration, topic, beat_index, seed=rng.randrange(1 << 30))


# name -> builder
_BUILDERS = {
    "terminal": _b_terminal, "counter": _b_counter, "stats": _b_stats, "bars": _b_bars,
    "line": _b_line, "percent": _b_percent, "pie": _b_pie, "versus": _b_versus,
    "timeline": _b_timeline, "flow": _b_flow, "list": _b_list, "quote": _b_quote,
    "title": _b_title, "kinetic": _b_kinetic, "icons": _b_icons, "myth": _b_myth,
    "collage": _b_collage,
}


# ---------------------------------------------------------------------------
# picker
# ---------------------------------------------------------------------------

def plan_weights(facts, narration, topic) -> dict[str, float]:
    """Which graphic types the narration supports, and how strongly."""
    lower = " " + narration.lower() + " "
    nums, clauses, kws, ticks = facts["nums"], facts["clauses"], facts["kw"], facts["ticks"]
    w: dict[str, float] = {}
    if ticks:
        w["terminal"] = 4.0
    if nums:
        w["counter"] = 2.8
        if len(nums) >= 2:
            w["stats"] = 2.6
        if _bars_fact(facts):
            w["bars"] = 3.0
        if _line_fact(facts):
            w["line"] = 2.4
        if any(n.get("suffix") == "%" and 0 <= n["value"] <= 100 for n in nums):
            w["percent"] = 3.0
        if any(len(fam) >= 2 and len({n["label"].lower() for n in fam}) >= 2 for fam in _families(nums)):
            w["pie"] = 1.8
    if _versus_fact(facts, lower) and (_compare_cues(lower) or " versus " in lower):
        w["versus"] = 3.2
    elif _compare_cues(lower) and len(clauses) >= 2:
        w["versus"] = 2.8
    if _timeline_fact(facts, lower):
        w["timeline"] = 2.8
    if _flow_fact(facts):
        w["flow"] = 2.2
    if len({c.lower() for c in clauses}) >= 2:
        w["list"] = 2.4
    if _myth_cues(lower) and len(clauses) >= 2:
        w["myth"] = 2.8
    if clauses:
        w["quote"] = 1.5
    if topic or kws:
        w["title"] = 0.9
    if len([k for k in kws if len(k) <= 12 and k not in _ICON_STRIP]) >= 2:
        w["kinetic"] = 1.1
    if len([k for k in kws if len(k) >= 3 and k not in _ICON_STRIP]) >= 2:
        w["icons"] = 1.4
    # (collages are not weighted here: lemo_style.prepare injects them through the per-video
    # gate + budget, so they stay an occasional surprise instead of piling up)
    return w


def pick_graphic(narration: str, beat_index: int = 0, topic: str = "", seed=None) -> dict:
    """Pick a grounded graphic type for this beat and build its spec.

    The choice varies per render (time-seeded) and per beat; types already used earlier
    in the same video are heavily penalised. `seed` (or GRAPHIC_SEED) makes it repeatable.
    """
    global _HISTORY
    narration = str(narration or "")
    topic = str(topic or "")
    if beat_index == 0:
        _HISTORY = []
    if seed is None:
        env = os.environ.get("GRAPHIC_SEED")
        if env:
            seed = env
        else:
            seed = time.time_ns()
    digest = hashlib.sha1((narration + "|" + topic).encode("utf-8")).hexdigest()[:8]
    rng = random.Random(f"{seed}|{beat_index}|{digest}")

    clean = _clean(narration)
    facts = {
        "nums": extract_numbers(narration, topic),
        "clauses": _clauses(narration),
        "kw": keywords((topic + " " + clean).strip(), 10),
        "ticks": _has_ticks(narration),
    }
    weights = plan_weights(facts, clean, topic)
    if not any(v > 0 for v in weights.values()):
        weights["title"] = 1.0

    # diversity: penalise what this video already showed
    counts = {k: _HISTORY.count(k) for k in weights}
    for k in list(weights):
        if counts[k]:
            weights[k] *= 0.22 ** counts[k]
    # jitter so identical inputs still vary between renders
    for k in list(weights):
        weights[k] *= rng.uniform(0.65, 1.35)
    names = sorted(weights)
    total = sum(weights[n] for n in names)
    x = rng.random() * total
    chosen = names[-1]
    for n in names:
        x -= weights[n]
        if x < 0:
            chosen = n
            break
    spec = _BUILDERS[chosen](facts, clean, topic, beat_index, rng)
    if spec is None:
        # should not happen (weights only include supported types) - fall back safely
        for alt in ("quote", "title", "collage"):
            spec = _BUILDERS[alt](facts, clean, topic, beat_index, rng)
            if spec:
                chosen = alt
                break
    if spec is None:
        spec = {"type": "collage", "layout": "hero", "panels": [{"kind": "icon", "icon": "sparkles", "label": _trim(topic, 26) or "Key idea"}]}
    _HISTORY.append(str(spec.get("type", chosen)))
    return spec


def reset_history():
    global _HISTORY
    _HISTORY = []
