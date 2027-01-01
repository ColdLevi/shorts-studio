"""Collage beats: build a multi-panel "moodboard" graphic spec from a beat's narration.

A collage is a single code-drawn graphic (remotion/src/story/collage.tsx) with 2-6 panels
(stat, bars, spark, terminal, list, quote, icon) laid out as hero / mosaic / strip / scatter.
Everything shown comes from the narration (numbers, clauses, keywords), so the cards stay
truthful to what the voiceover says. Used by lemo_style for code-first styles, both directly
("collage" graphic type) and occasionally as a surprise beat ("occasionally produce collage
sets") controlled by COLLAGE_CHANCE (default 0.18) and COLLAGE_SEED (tests).

Offline: python3 tools/collage.py --narration "..." --topic "..." --seed 1
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import time

MAX_PANELS = 5


# ---------------------------------------------------------------------------
# text helpers
# ---------------------------------------------------------------------------

_STOP = {
    "a", "an", "the", "and", "or", "but", "if", "then", "so", "because", "as", "of", "to", "in", "on",
    "at", "for", "with", "from", "by", "about", "into", "over", "after", "before", "between", "under",
    "is", "are", "was", "were", "be", "been", "being", "am", "do", "does", "did", "done", "have", "has",
    "had", "will", "would", "can", "could", "should", "may", "might", "must", "shall", "this", "that",
    "these", "those", "it", "its", "they", "them", "their", "there", "here", "we", "us", "our", "you",
    "your", "he", "she", "his", "her", "i", "me", "my", "not", "no", "yes", "just", "very", "really",
    "actually", "simply", "basically", "only", "also", "too", "more", "most", "much", "many", "some",
    "any", "all", "every", "each", "other", "another", "such", "than", "when", "where", "which", "who",
    "what", "why", "how", "while", "without", "within", "through", "per", "up", "down", "out", "off",
    "get", "gets", "got", "getting", "make", "makes", "made", "making", "use", "uses", "used", "using",
    "one", "two", "three", "first", "second", "third", "next", "now", "like", "even", "still", "way",
    "thing", "things", "stuff", "lot", "bit", "let", "lets", "go", "goes", "going", "went", "come",
    "comes", "came", "take", "takes", "took", "give", "gives", "gave", "say", "says", "said", "see",
    "sees", "saw", "know", "knows", "knew", "think", "thinks", "thought", "want", "wants", "wanted",
    "need", "needs", "needed", "keep", "keeps", "kept", "put", "puts", "run", "runs", "ran", "call",
    "calls", "called", "try", "tries", "tried", "work", "works", "worked", "look", "looks", "looked",
    "tell", "tells", "told", "ask", "asks", "asked", "seem", "seems", "seemed", "feel", "feels", "felt",
    "always", "never", "often", "sometimes", "usually", "mostly", "probably", "nearly", "almost",
    "literally", "truly", "definitely", "certainly", "exactly", "especially", "quite", "pretty",
    "rather", "enough", "instead", "ever", "still", "already", "even", "again", "once", "rather",
    "notice", "notices", "noticed", "known", "name", "named", "mean", "means", "meant", "play", "plays",
    "played", "save", "saves", "saved", "pass", "passes", "passed", "hold", "holds", "held", "push",
    "pushes", "pushed", "stay", "stays", "stayed", "sit", "sits", "sitting", "appear", "appears",
    "happen", "happens", "happened", "start", "starts", "started", "begin", "begins", "began",
    "remain", "remains", "continue", "continues", "become", "becomes", "became", "find", "finds",
    "found", "show", "shows", "shown", "turn", "turns", "turned", "move", "moves", "moved",
}

_WORD_RE = re.compile(r"[A-Za-z][A-Za-z0-9'\-]*")

_ICON_RULES = [
    (("database", "redis", "postgres", "sql", "table", "cache", "store", "storage", "bucket", "queue"), "database"),
    (("server", "api", "backend", "service", "host", "endpoint", "request", "requests", "rps"), "server"),
    (("lock", "auth", "login", "password", "secret", "token", "key", "encrypt", "secure"), "lock"),
    (("shield", "protect", "limit", "limiter", "rate", "throttle", "guard", "firewall", "ddos"), "shield"),
    (("clock", "time", "second", "seconds", "minute", "latency", "delay", "wait"), "clock"),
    (("timer", "timeout", "expire", "ttl", "deadline", "countdown"), "timer"),
    (("zap", "fast", "speed", "quick", "instant", "burst", "spike", "spikes"), "zap"),
    (("network", "node", "graph", "cluster", "mesh", "distributed", "connect", "connection"), "network"),
    (("cloud", "deploy", "deployment", "aws", "docker", "kubernetes", "ship", "release"), "cloud"),
    (("bug", "error", "fail", "failed", "crash", "broken", "leak", "leaks", "leaking", "overflow"), "bug"),
    (("code", "function", "script", "python", "javascript", "class", "method", "snippet", "logs", "log"), "code"),
    (("terminal", "command", "shell", "cli", "bash", "console"), "terminal"),
    (("gauge", "capacity", "threshold", "metric", "metrics", "measure", "monitor"), "gauge"),
    (("user", "users", "people", "team", "customer", "customers", "developer", "developers", "engineer"), "users"),
    (("cpu", "processor", "core", "thread", "process", "memory", "ram", "heap"), "cpu"),
    (("globe", "world", "global", "internet", "web", "region"), "globe"),
    (("chart", "data", "trend", "growth", "statistics", "stats", "number", "numbers"), "activity"),
    (("layer", "layers", "stack", "pipeline", "flow", "stages"), "layers"),
    (("git", "branch", "commit", "merge", "version"), "git-branch"),
    (("airplane", "airplanes", "plane", "planes", "flight", "wing", "wings", "jet"), "plane"),
    (("window", "windows", "pane", "panes", "glass", "frame"), "frame"),
    (("air", "pressure", "psi", "vacuum", "wind", "breath"), "wind"),
    (("hole", "crack", "cracks", "cracked", "puncture", "gap"), "circle-dot"),
    (("memory", "remember", "remembered", "brain", "recall"), "brain"),
    (("battery", "charge", "charging", "charger", "power"), "battery-charging"),
    (("speed", "mph", "velocity", "acceleration"), "gauge"),
    (("money", "price", "cost", "costs", "dollar", "dollars", "pay", "paid", "bill"), "dollar-sign"),
    (("idea", "ideas", "brain", "think", "mind", "learning"), "lightbulb"),
    (("book", "guide", "read", "reading", "lesson", "course"), "book-open"),
]

# Filler words that make a number's surrounding clause read badly as a card label.
_LABEL_TAIL = {
    "holds", "hold", "has", "have", "had", "is", "are", "was", "were", "be", "been", "grows", "grow",
    "by", "at", "in", "on", "of", "to", "for", "with", "per", "every", "each", "a", "an", "the", "and",
    "or", "that", "which", "from", "over", "under", "up", "down", "about", "around", "reaches", "reach",
    "hits", "hit", "takes", "take", "uses", "use", "needs", "need", "gives", "give", "runs", "run",
    "adds", "add", "gets", "get", "starts", "start", "ends", "end", "drops", "drop", "rises", "rise",
    "costs", "cost", "caps", "cap", "limits", "limit", "drain", "drains", "can", "will", "would", "could",
    "should", "than", "then", "so", "second", "seconds", "ms", "milliseconds", "minute", "minutes",
    "hour", "hours", "day", "days", "percent", "once", "after", "before", "when", "while",
    "allow", "allows", "handle", "handles", "serve", "serves", "support", "supports", "process",
    "processes", "store", "stores", "contain", "contains", "require", "requires", "provide", "provides",
}


_LABEL_CONNECTORS = {"at", "by", "in", "on", "of", "to", "for", "with", "per", "every", "each", "and", "or", "the", "a", "an", "that", "which", "from"}


def _clean_label(text: str, maxlen: int = 42) -> str:
    """Trim a label's trailing filler words ("It grows by ... every hour" -> "It grows")."""
    words = [w.strip(".,:;!?\"'") for w in _clean(text).split()]
    words = [w for w in words if w]
    while len(words) > 2 and words[-1].lower() in _LABEL_TAIL:
        words.pop()
    while len(words) > 1 and words[-1].lower() in _LABEL_CONNECTORS:
        words.pop()
    label = _trim(" ".join(words).strip(" ,:;-—–"), maxlen)
    return label[:1].upper() + label[1:] if label else label


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[*_`#>]+", " ", str(text or ""))).strip()


def _trim(text: str, maxlen: int) -> str:
    text = _clean(text).strip(" .,:;!?-—–")
    if len(text) <= maxlen:
        return text
    cut = text[: maxlen - 1].rsplit(" ", 1)[0].rstrip(" ,:;-—–")
    return (cut or text[: maxlen - 1]) + "…"


def _words(text: str) -> list[str]:
    return [w.lower() for w in _WORD_RE.findall(str(text or ""))]


def _stem(w: str) -> str:
    w = w.lower()
    if w.endswith("'s"):
        w = w[:-2]
    for suf in ("ies", "ing", "ed", "es", "s", "e"):
        if len(w) > 3 + len(suf) and w.endswith(suf):
            return w[: -len(suf)]
    return w


def keywords(text: str, limit: int = 6) -> list[str]:
    """Salient lower-case words ordered by frequency (ties: first seen), simple-stem de-duped."""
    seen: dict[str, int] = {}
    first: dict[str, int] = {}
    surface: dict[str, str] = {}
    for w in _words(text):
        if len(w) < 3 or w in _STOP or w.isdigit():
            continue
        key = _stem(w)
        if key in _STOP or len(key) < 3:
            continue
        if key not in seen:
            seen[key] = 0
            first[key] = len(first)
            surface[key] = w.lower()
        seen[key] += 1
    return [surface[k] for k in sorted(seen, key=lambda k: (-seen[k], first[k]))][:limit]


def _clauses(text: str) -> list[str]:
    """Split narration into short, presentable phrases."""
    raw = _clean(text)
    parts = re.split(
        r"(?<=[.!?;:])\s+|\s+[—–]\s+|,\s+(?:and|but|so|then|which|that|because|while|when)\s+|,\s+|\s+(?:and|but|so|then)\s+",
        raw,
    )
    out: list[str] = []
    for p in parts:
        p = re.sub(r"^(?:and|but|so|then|now|also|plus|first|second|third|next|finally|basically|actually|look|here\s+(?:is|are)|here'?s|there'?s|because|since|well)\b[,\s]*", "", p.strip(), flags=re.I)
        p = p.strip(" .,:;!?-—–\"'")
        words = p.split()
        if len(words) < 2 or len(p) < 8:
            continue
        if len(p) > 64:
            p = _trim(p, 64)
        if p:
            out.append(p[0].upper() + p[1:])
    # de-dupe, keep order
    res: list[str] = []
    seen: set[str] = set()
    for p in out:
        k = p.lower()
        if k not in seen:
            seen.add(k)
            res.append(p)
    return res


# ---------------------------------------------------------------------------
# numbers
# ---------------------------------------------------------------------------

_NUM_RE = re.compile(
    r"(?<![\w.])(?P<pre>[$€£])?\s?(?P<num>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"
    r"(?:[-\s]*(?P<unit>%|percent\b|x\b|ms\b|milliseconds?\b|s\b|sec(?:onds?)?\b|min(?:utes?)?\b|hours?\b|days?\b|"
    r"rps\b|req/s\b|requests?\b|tokens?\b|users?\b|KB\b|MB\b|GB\b|TB\b|K\b|M\b|B\b|thousand\b|million\b|billion\b|"
    r"psi\b|feet\b|foot\b|ft\b|inch(?:es)?\b|miles?\b|mi\b|km\b|kilometers?\b|kilograms?\b|kg\b|pounds?\b|lbs?\b|"
    r"watts?\b|volts?\b|hz\b|khz\b|mhz\b|ghz\b|fps\b|bits?\b|bytes?\b|degrees?\b|celsius\b|fahrenheit\b))?",
    re.I,
)
_MULT = {"thousand": 1e3, "k": 1e3, "million": 1e6, "m": 1e6, "billion": 1e9, "b": 1e9}
# units outside the common families: display suffix and their own family so they never share a chart
_EXTRA_UNITS = {
    "psi": " psi", "feet": " ft", "foot": " ft", "ft": " ft", "inch": " in", "inches": " in",
    "mile": " mi", "miles": " mi", "mi": " mi", "km": " km", "kilometer": " km", "kilometers": " km",
    "kg": " kg", "kilogram": " kg", "kilograms": " kg", "pound": " lb", "pounds": " lb", "lb": " lb", "lbs": " lb",
    "watt": " W", "watts": " W", "volt": " V", "volts": " V", "hz": " Hz", "khz": " kHz", "mhz": " MHz",
    "ghz": " GHz", "fps": " fps", "bit": " bit", "bits": " bit", "byte": " B", "bytes": " B",
    "degree": "°", "degrees": "°", "celsius": "°C", "fahrenheit": "°F",
}
_UNIT_FAMILY = {
    "": "count", "%": "percent", "percent": "percent", "x": "fold", "ms": "time", "millisecond": "time",
    "milliseconds": "time", "s": "time", "sec": "time", "second": "time", "seconds": "time", "min": "time",
    "minute": "time", "minutes": "time", "hour": "time", "hours": "time", "day": "time", "days": "time",
    "rps": "rate", "req/s": "rate", "request": "count", "requests": "count", "token": "count",
    "tokens": "count", "user": "count", "users": "count", "kb": "bytes", "mb": "bytes", "gb": "bytes",
    "tb": "bytes", "k": "count", "m": "count", "b": "count", "thousand": "count", "million": "count",
    "billion": "count",
}


def extract_numbers(text: str, topic: str = "") -> list[dict]:
    """Numbers in narration with their unit, display value and a label drawn from the clause."""
    text = _clean(text)
    # split into clauses that keep numbers attached to their context
    chunks = re.split(r"(?<=[.!?;])\s+|\s+[—–]\s+|,\s+(?:and|but|so|then|which|that)\s+|,\s+|\s+(?:and|but|so|then)\s+", text)
    out: list[dict] = []
    seen: set[tuple] = set()
    for chunk in chunks:
        for m in _NUM_RE.finditer(chunk):
            raw = m.group(0).strip()
            pre = m.group("pre") or ""
            unit_raw = (m.group("unit") or "").strip()
            unit_l = unit_raw.lower().rstrip(".")
            try:
                base = float(m.group("num").replace(",", ""))
            except ValueError:
                continue
            mult = _MULT.get(unit_l)
            value = base * mult if mult else base
            # canonical suffix for display
            if unit_l == "%" or unit_l == "percent":
                suffix, family = "%", "percent"
            elif unit_l in ("thousand", "million", "billion", "k", "m", "b"):
                suffix, family = "", "count"
            elif unit_l == "x":
                suffix, family = "x", "fold"
            elif unit_l == "ms" or unit_l.startswith("millisecond"):
                suffix, family = "ms", "time"
            elif unit_l.startswith("min"):
                suffix, family = " min", "time"
            elif unit_l.startswith("hour"):
                suffix, family = "h", "time"
            elif unit_l.startswith("day"):
                suffix, family = "d", "time"
            elif unit_l in ("s", "sec", "second", "seconds"):
                suffix, family = "s", "time"
            elif unit_l in ("rps", "req/s"):
                suffix, family = " rps", "rate"
            elif unit_l in ("request", "requests"):
                suffix, family = " req", "count"
            elif unit_l in ("token", "tokens"):
                suffix, family = " tokens", "count"
            elif unit_l in ("user", "users"):
                suffix, family = " users", "count"
            elif unit_l in ("kb", "mb", "gb", "tb"):
                suffix, family = " " + unit_l.upper(), "bytes"
            elif unit_l in _EXTRA_UNITS:
                suffix, family = _EXTRA_UNITS[unit_l], "unit:" + _EXTRA_UNITS[unit_l].strip().lower()
            else:
                suffix, family = "", "count"
            decimals = 0 if float(value).is_integer() else 1
            key = (round(value, 6), family)
            if key in seen:
                continue
            seen.add(key)
            # label: the clause with the number itself removed
            label = chunk
            label = label.replace(raw, "  ")
            # drop connectors left dangling where the number was ("costs [5 ms] of latency")
            label = re.sub(r"\s{2,}(?:of|at|by|in|to|for|with|per)\b", " ", label, flags=re.I)
            label = re.sub(r"\b(?:of|at|by|in|to|for|with|per)\s{2,}", " ", label, flags=re.I)
            label = re.sub(r"\b(?:about|around|roughly|nearly|almost|only|just|over|under|more than|less than|up to)\b", " ", label, flags=re.I)
            label = _clean_label(label, 42)
            if len(label) < 4:
                label = _trim(topic or "Total", 42)
            out.append({
                "value": int(value) if float(value).is_integer() else round(value, 2),
                "family": family,
                "prefix": pre,
                "suffix": suffix,
                "decimals": decimals,
                "label": label,
                "raw": raw,
            })
    return out


# ---------------------------------------------------------------------------
# panel builders
# ---------------------------------------------------------------------------

def _stat_panel(num: dict, accent: bool = True) -> dict:
    return {
        "kind": "stat", "value": num["value"], "label": num["label"],
        "prefix": num.get("prefix", ""), "suffix": num.get("suffix", ""),
        "decimals": num.get("decimals", 0), "accent": accent,
    }


def _bars_panel(nums: list[dict]) -> dict | None:
    """Only when at least two numbers share a unit family (so bars compare like with like)."""
    by_family: dict[str, list[dict]] = {}
    for n in nums:
        by_family.setdefault(n["family"], []).append(n)
    fams = [f for f in by_family.values() if len(f) >= 2]
    if not fams:
        return None
    fam = max(fams, key=len)[:4]
    items, labels_seen = [], set()
    for n in fam:
        lab = n["label"]
        if lab.lower() in labels_seen:
            continue
        labels_seen.add(lab.lower())
        items.append({"label": lab, "value": abs(n["value"])})
    if len(items) < 2:
        return None
    return {"kind": "bars", "label": "Side by side", "items": items}


def _spark_panel(nums: list[dict]) -> dict | None:
    by_family: dict[str, list[dict]] = {}
    for n in nums:
        by_family.setdefault(n["family"], []).append(n)
    fams = [f for f in by_family.values() if len(f) >= 3]
    if not fams:
        return None
    fam = max(fams, key=len)[:24]
    vals = [abs(n["value"]) for n in fam]
    if len(set(vals)) < 2:
        return None
    return {"kind": "spark", "label": "Trend", "values": vals, "suffix": fam[0].get("suffix", "")}


def _list_panel(phrases: list[str], label: str | None = None) -> dict | None:
    items = [_trim(p, 46) for p in phrases][:4]
    if not items:
        return None
    return {"kind": "list", "label": label, "items": items}


def _quote_panel(text: str, label: str | None = None) -> dict | None:
    t = _trim(text, 130)
    if len(t) < 8:
        return None
    return {"kind": "quote", "text": t, "label": label}


def _icon_for(text: str) -> str:
    low = " " + " ".join(_words(text)) + " "
    for words, icon in _ICON_RULES:
        if any(re.search(r"(?<![a-z])" + re.escape(w) + r"(?![a-z])", low) for w in words):
            return icon
    return "sparkles"


def _icon_panel(keyword_text: str, label: str) -> dict:
    return {"kind": "icon", "icon": _icon_for(keyword_text), "label": _trim(label, 30) or "Idea"}


def _terminal_panel(narration: str, topic: str, phrases: list[str], has_list: bool = False) -> dict | None:
    """A mini terminal, only when the narration actually quotes a command or snippet."""
    ticks = [t.strip() for t in re.findall(r"`([^`]{2,64})`", str(narration or "")) if t.strip()]
    if not ticks:
        return None
    title = _trim(topic, 26).lower() if topic else "terminal"
    lines: list[dict] = []
    first = ticks[0]
    lines.append({"text": _trim(first if first.startswith("$") else "$ " + first, 46), "kind": "cmd"})
    for t in ticks[1:3]:
        lines.append({"text": _trim(t, 46), "kind": "out"})
    # only echo a narration line when there is no list card already carrying the script
    if not has_list and phrases:
        lines.append({"text": _trim(phrases[0], 46), "kind": "out"})
    lines.append({"text": "✓ done", "kind": "ok"})
    return {"kind": "terminal", "title": title, "lines": lines[:5]}


# ---------------------------------------------------------------------------
# collage builder
# ---------------------------------------------------------------------------

_LAYOUTS = {
    2: ["hero", "mosaic", "scatter"],
    3: ["hero", "mosaic", "strip", "scatter"],
    4: ["hero", "mosaic", "scatter"],
    5: ["hero", "mosaic"],
    6: ["mosaic"],
}


def build_collage(narration: str, topic: str = "", beat_index: int = 0, seed: int | None = None,
                  layout: str | None = None, target: int | None = None) -> dict:
    """Build a collage graphic spec whose panels come from the narration."""
    if seed is None:
        seed = (int(time.time() * 1000) % 1_000_000) ^ ((beat_index + 1) * 2654435761)
    rng = random.Random(seed)
    narration = str(narration or "").strip()
    topic = str(topic or "").strip()
    source = narration or topic or "Quick idea"

    phrases = _clauses(narration) or _clauses(topic)
    nums = extract_numbers(narration or topic, topic)
    kw = keywords((topic + " " + narration).strip(), 8) or ["idea"]
    ranked = sorted(nums, key=lambda n: -abs(n["value"]))

    def norm(s: str) -> str:
        return _clean(str(s or "")).rstrip("…. ").lower()

    used_text: set[str] = set()
    used_labels: set[str] = set()

    def free_label(label: str | None) -> bool:
        if not label:
            return True
        k = norm(label)
        if k in used_labels:
            return False
        used_labels.add(k)
        return True

    panels: list[dict] = []
    primary: dict | None = None
    primary_num = ranked[0] if ranked else None
    if primary_num:
        primary = _stat_panel(primary_num)
        used_labels.add(norm(primary["label"]))
        used_text.add(norm(primary["label"]))
    elif phrases:
        # a long, punchy clause makes the best hero quote
        best = max(phrases[:4], key=lambda p: min(len(p), 70))
        lab = _trim(topic, 30) or None
        primary = _quote_panel(best, lab)
        if primary:
            used_text.add(norm(primary["text"]))
            if lab:
                used_labels.add(norm(lab))
    if primary:
        panels.append(primary)

    # bars / spark from the OTHER numbers (the primary stat already owns its number)
    rest = ranked[1:]
    bars_values: list[float] = []
    if rest:
        if rng.random() < 0.72:
            bars = _bars_panel(rest)
            if bars:
                panels.append(bars)
                bars_values = [float(it["value"]) for it in bars["items"]]
                for it in bars["items"]:
                    used_labels.add(norm(it["label"]))
        if rng.random() < 0.65:
            spark = _spark_panel(rest)
            if spark and [float(v) for v in spark["values"]] != bars_values:
                panels.append(spark)

    # list of key points: clauses not already shown by the quote, and not the clause that
    # only repeats the primary stat's number (a clause bringing other numbers is still useful)
    num_token = re.search(r"[\d.,]+", primary_num["raw"]).group(0) if primary_num else None
    list_src = [p for p in phrases if norm(p) not in used_text]
    if num_token:
        def nums_in(clause: str) -> list[str]:
            return re.findall(r"(?<![\d.,])\d[\d.,]*(?![\d.,])", clause)
        without = [p for p in list_src
                   if num_token not in nums_in(p) or any(x != num_token for x in nums_in(p))]
        if len(without) >= 2:
            list_src = without
    if len(list_src) >= 2:
        lp = _list_panel(list_src, "Key points")
        if lp:
            panels.append(lp)
            for it in lp["items"]:
                used_text.add(norm(it))
                used_labels.add(norm(it))

    has_list = any(p["kind"] == "list" for p in panels)
    term = _terminal_panel(narration, topic, phrases, has_list=has_list)
    if term and rng.random() < 0.8:
        panels.append(term)

    # icon card built from the strongest keyword; never repeat a label already on screen
    icon_text = " ".join(kw) or source
    used_words = {w for lab in used_labels for w in _words(lab)}
    unused_kw = [k for k in kw if _stem(k) not in {_stem(u) for u in used_words}]
    topic_label = _clean(topic)
    if topic_label and len(topic_label) <= 24 and rng.random() < 0.35 and norm(topic_label) not in used_labels:
        icon_label, icon_icon = topic_label, _icon_for(topic)
    else:
        pick_kw = next((k for k in unused_kw if _icon_for(k) != "sparkles"), None) or (unused_kw[0] if unused_kw else kw[0])
        icon_label = pick_kw[:1].upper() + pick_kw[1:]
        icon_icon = _icon_for(pick_kw)
        free_label(icon_label)
    panels.append({"kind": "icon", "icon": icon_icon, "label": _trim(icon_label, 30) or "Key idea"})

    # de-dupe by kind (a second stat/icon is allowed but rarely produced)
    picked: list[dict] = []
    seen_kinds: dict[str, int] = {}
    for p in panels:
        k = p["kind"]
        limit = 2 if k in ("stat", "icon") else 1
        if seen_kinds.get(k, 0) >= limit:
            continue
        seen_kinds[k] = seen_kinds.get(k, 0) + 1
        picked.append(p)

    # at least 3 panels: pad with unused quotes, then extra icon cards with fresh keyword labels
    for p in phrases:
        if len(picked) >= 3:
            break
        if norm(p) in used_text:
            continue
        q = _quote_panel(p)
        if q:
            picked.append(q)
            used_text.add(norm(p))
    for k in kw:
        if len(picked) >= 3:
            break
        lab = k[:1].upper() + k[1:]
        if lab and free_label(lab):
            picked.append({"kind": "icon", "icon": _icon_for(k), "label": lab})
    if len(picked) < 2:
        picked.append(_icon_panel(source, _trim(topic, 26) or "Key idea"))
    if len(picked) < 3 and phrases:
        picked.append(_quote_panel(source, None) or _icon_panel(source, "Key idea"))
    picked = [p for p in picked if p]

    # drop the terminal/list first when too rich, keep the stat/quote/bars/spark/icon mix
    if len(picked) > MAX_PANELS:
        for k in ("terminal", "list", "icon", "spark", "bars"):
            if len(picked) <= MAX_PANELS:
                break
            idx = next((i for i in range(len(picked) - 1, 0, -1) if picked[i]["kind"] == k), None)
            if idx is not None:
                picked.pop(idx)
    picked = picked[:6]

    n = len(picked)
    if target and 2 <= target <= min(6, n):
        picked = picked[:target]
        n = len(picked)
    kinds = {p["kind"] for p in picked}
    options = _LAYOUTS.get(n, ["mosaic"])
    # narrow strip columns only work for compact panels (stat/bars/spark/icon), never lists/quotes/terminals
    if kinds & {"list", "quote", "terminal"}:
        options = [l for l in options if l != "strip"] or ["mosaic"]
        if layout == "strip":
            layout = None
    if layout not in ("hero", "mosaic", "strip", "scatter") or (layout == "strip" and (n > 4 or "strip" not in options)):
        # hero layout wants a big primary first panel; that's always true here
        layout = rng.choice(options)

    return {"type": "collage", "layout": layout, "panels": picked}


def collage_chance() -> float:
    try:
        return max(0.0, min(1.0, float(os.environ.get("COLLAGE_CHANCE", "0.18"))))
    except ValueError:
        return 0.18


def collage_video_gate() -> bool:
    """Per-video roll: only a share of videos (COLLAGE_VIDEO_CHANCE, default 0.45) get any collage.

    Setting COLLAGE_CHANCE explicitly bypasses the gate (per-beat probability, used by tests).
    """
    if os.environ.get("COLLAGE_CHANCE") is not None:
        return True
    try:
        vc = float(os.environ.get("COLLAGE_VIDEO_CHANCE", "0.45"))
    except ValueError:
        vc = 0.45
    seed = os.environ.get("COLLAGE_SEED")
    rng = random.Random((seed + ":video") if seed else time.time_ns())
    return rng.random() < vc


def maybe_collage(narration: str, topic: str = "", beat_index: int = 0, chance: float | None = None,
                  seed: int | None = None) -> dict | None:
    """Return a collage spec with probability `chance`, else None.

    Default chance: COLLAGE_CHANCE if set, otherwise 0.5 (only inside a video that passed
    collage_video_gate(); the caller's collage budget caps it at two per video).
    """
    if chance is None:
        chance = collage_chance() if os.environ.get("COLLAGE_CHANCE") is not None else 0.5
    if chance <= 0:
        return None
    env_seed = os.environ.get("COLLAGE_SEED")
    if seed is None and env_seed:
        try:
            seed = int(env_seed)
        except ValueError:
            seed = None
    if seed is None:
        seed = (int(time.time() * 1000) % 1_000_000) ^ ((beat_index + 1) * 0x9E3779B1)
    rng = random.Random(seed)
    if rng.random() >= chance:
        return None
    return build_collage(narration, topic=topic, beat_index=beat_index, seed=rng.randrange(1 << 30))


def main():
    ap = argparse.ArgumentParser(description="Build a collage graphic spec from narration")
    ap.add_argument("--narration", default="")
    ap.add_argument("--topic", default="")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--layout", default=None)
    a = ap.parse_args()
    print(json.dumps(build_collage(a.narration, a.topic, 0, a.seed, a.layout), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
