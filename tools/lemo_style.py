"""Style cards (styles/lemo-*.json): a fixed look plus the rules the director follows. Marker: step-cards.
Off unless STUDIO_CARDS=on. A video uses a card when the request names it ("lemo watercolor") or when the
STUDIO_STYLE variable names it. Nothing here prints on import."""
import glob, json, os, re, sys
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Ensure tools directory is in path for visual_references import
TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)


def enabled():
    return os.getenv("STUDIO_CARDS", "off").strip().lower() in ("on", "1", "true")


def cards():
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, "styles", "lemo-*.json"))):
        try:
            c = json.load(open(p, encoding="utf-8"))
            if c.get("id") and c.get("director"):
                out.append(c)
        except Exception as e:
            print("style card unreadable:", p, e)
    return out


def _norm(s):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", str(s or "").lower()).split())


def get(cid):
    n = _norm(cid)
    if not enabled() or not n:
        return None
    for c in cards():
        if n in (_norm(c["id"]), _norm(c.get("name"))):
            return c
    return None


def find(spec):
    """The card this request asks for. A name in the request wins over the STUDIO_STYLE variable."""
    if not enabled():
        return None
    spec = spec or {}
    c = get(spec.get("style_preset"))
    if c:
        return c
    words = [spec.get(k) for k in ("style", "topic", "title")]
    words += [b.get("direction") for b in spec.get("beats") or [] if isinstance(b, dict)]
    text = " %s " % _norm(" ".join(str(w) for w in words if w))
    for c in cards():
        if any(" %s " % n in text for n in (_norm(c["id"]), _norm(c.get("name"))) if n):
            return c
    forced = _norm(os.getenv("STUDIO_STYLE", ""))
    if forced and forced not in ("off", "none"):
        c = get(forced) or get("lemo " + forced)
        if c:
            return c
        print("style card: STUDIO_STYLE %r matches no card (have: %s)" % (forced, ", ".join(x["id"] for x in cards())))
    return None


def prepare(spec):
    """Rewrite a new request so the card's look holds. Changes spec in place. Returns the card, or None."""
    c = find(spec)
    if not c:
        return None
    spec["style_preset"] = c["id"]
    spec["style"] = c["image_style"]
    spec["accent"] = c["style_tokens"]["accent"]
    spec["music"] = c["music"]
    spec["music_volume"] = c["music_volume"]
    spec["max_hold"] = c["max_hold"]
    if c.get("director_style"):
        spec["director_style"] = c["director_style"]
    if c.get("camera_style"):
        spec["camera_style"] = c["camera_style"]
    for k in ("caption_style", "caption_font", "style_tokens", "title_style"):
        spec.pop(k, None)
    
    # Code-first style: force graphic/scene tools, disable AI images
    is_code_first = c.get("id") == "lemo-code-first" or c.get("director_style") == "code-first"
    
    redrawn = 0
    # at most two collage beats per video, and only in a share of videos (occasional collage sets)
    collage_budget = 0
    last_collage_idx = -99  # never put two collages on adjacent beats
    collage_override = spec.get("collage_chance")
    if collage_override is not None:
        try:
            collage_budget = 2 if float(collage_override) > 0 else 0
        except (TypeError, ValueError):
            collage_override = None
    if collage_budget == 0 and collage_override is None:
        try:
            from collage import collage_video_gate
            if collage_video_gate():
                collage_budget = 2
        except Exception as e:
            print("collage gate skipped:", e)
    for i, b in enumerate(spec.get("beats") or []):
        # code-drawn cards, stock footage and AI video would break the look: every beat becomes a picture
        if b.pop("graphic", None) is not None or b.pop("scene", None) is not None:
            redrawn += 1
        
        if is_code_first:
            # Every beat is a code-drawn graphic grounded in its own narration: counters, charts,
            # terminals, diagrams and occasional multi-panel collages, all in one visual language.
            # (The old word-substring scene heuristic sent ordinary lines like "holds" to a generic
            # Pip room; set CODE_FIRST_SCENES=1 to bring that back if a story beat really needs it.)
            narration = (b.get("narration") or "").lower()
            want_scene = os.environ.get("CODE_FIRST_SCENES") == "1" and any(
                kw in narration for kw in ["character", "walkthrough", "demo scene", "pip style"])
            if want_scene:
                b["scene"] = b.get("scene") or {"pack": "whatif", "scene": "stage", "shot": "medium", "room": "study", "pose": "stand"}
                b["kind"] = "scene"
            else:
                g = _pick_graphic_type(narration, i, spec)
                if g.get("type") == "collage":
                    collage_budget = max(0, collage_budget - 1)
                    last_collage_idx = i
                # Occasionally swap a beat for a multi-panel collage built from its own narration.
                elif collage_budget > 0 and i - last_collage_idx >= 2:
                    try:
                        from collage import maybe_collage
                        if collage_override is not None:
                            cg = maybe_collage(b.get("narration") or "", spec.get("topic") or "", i, chance=float(collage_override))
                        else:
                            cg = maybe_collage(b.get("narration") or "", spec.get("topic") or "", i)
                        if cg:
                            g = cg
                            collage_budget -= 1
                            last_collage_idx = i
                    except Exception as e:
                        print("collage skipped:", e)
                b["graphic"] = g
                b["kind"] = "graphic"
                # Add grounded panels to the spec based on type and narration
                g = b["graphic"]
                # Compute facts from the beat's narration
                from collage import extract_numbers, _clauses, _trim as _ctrim, keywords
                narration = b.get("narration") or ""
                topic = spec.get("topic", "")
                nums = extract_numbers(narration, topic)
                clauses = _clauses(narration)
                kw = keywords((topic + " " + narration).strip(), 10) if topic or narration else []
                if "panels" not in g:
                    t = g.get("type", "")
                    if t == "counter" and nums:
                        top = max(nums, key=lambda n: abs(n["value"]))
                        g.setdefault("panels", []).append({
                            "kind": "counter",
                            "value": top["value"],
                            "label": _ctrim(top["label"], 42),
                            "prefix": top.get("prefix", ""),
                            "suffix": top.get("suffix", ""),
                            "decimals": top.get("decimals", 0)
                        })
                    elif t == "bars" and nums:
                        by_family = {}
                        for n in nums:
                            by_family.setdefault(n["family"], []).append(n)
                        fams = [f for f in by_family.values() if len(f) >= 2]
                        if fams:
                            fam = max(fams, key=len)[:4]
                            items = [{"label": _ctrim(n["label"], 30), "value": abs(n["value"])} for n in fam]
                            if len(items) >= 2:
                                g.setdefault("panels", []).append({
                                    "kind": "bars",
                                    "items": items,
                                    "title": _ctrim(topic, 32) or "Comparison"
                                })
                    elif t == "stats" and len(nums) >= 2:
                        items = [{"value": n["value"], "label": n["label"], "prefix": n.get("prefix", ""), "suffix": n.get("suffix", "")}
                                 for n in sorted(nums, key=lambda n: -abs(n["value"]))[:3]]
                        g.setdefault("panels", []).append({
                            "kind": "stats",
                            "items": items,
                            "title": _ctrim(topic, 32) or "By the numbers"
                        })
                    elif t == "quote" and clauses:
                        best = max(clauses[:4], key=lambda p: min(len(p), 70))
                        g.setdefault("panels", []).append({
                            "kind": "quote",
                            "text": _ctrim(best, 120),
                            "by": _ctrim(topic, 40) or "From the script"
                        })
                    elif t == "list" and len(clauses) >= 2:
                        items = [_ctrim(c, 40) for c in clauses[:4]]
                        g.setdefault("panels", []).append({
                            "kind": "list",
                            "items": items,
                            "title": _ctrim(topic, 32) or "Key points"
                        })
                    elif t == "flow" and len(clauses) >= 2:
                        g.setdefault("panels", []).append({
                            "kind": "flow",
                            "steps": clauses[:5],
                            "title": _ctrim(topic, 32) or "The process"
                        })
                    elif t in ("icon", "icons") and kw:
                        for k in kw:
                            if len(k) >= 3:
                                g.setdefault("panels", []).append({
                                    "kind": "icon",
                                    "icon": k[:1].lower(),
                                    "label": _ctrim(k, 30)
                                })
                                break
                    elif t == "title" and topic:
                        g.setdefault("panels", []).append({
                            "kind": "title",
                            "text": _ctrim(topic, 42),
                            "sub": _ctrim(" ".join(clauses[:1]) or "", 48) if clauses else ""
                        })
                    # Ensure panels list isn't empty
                    if not g.get("panels"):
                        g.setdefault("panels", []).append({
                            "kind": "icon",
                            "icon": "sparkles",
                            "label": _ctrim(topic or "idea", 30)
                        })
                b["graphic"] = g
            # Disable AI image tools
            b["tool"] = "graphic"
        else:
            if str(b.get("tool") or "").lower() in ("stock", "higgsfield", "huggingface", "pixellab"):
                b["tool"] = "flux"
        
        b.pop("still", None)
        if not str(b.get("image_prompt") or "").strip():
            b["image_prompt"] = "A clear scene that shows this: " + str(b.get("narration") or spec.get("topic") or "")[:240]
    
    if is_code_first:
        print("style card: %s (CODE-FIRST: all beats forced to graphic/scene, AI images disabled)" % c["id"])
    else:
        print("style card: %s (%d graphic card(s) turned into pictures)" % (c["id"], redrawn))
    return c


def _pick_graphic_type(narration: str, beat_index: int, spec=None):
    """Pick a code-drawn graphic grounded in the narration (graphic_plan), varied per render."""
    topic = (spec or {}).get("topic", "")
    try:
        from graphic_plan import pick_graphic
        return pick_graphic(narration or "", beat_index, topic or "")
    except Exception as e:
        print(f"graphic_plan failed: {e}, falling back to visual references")
    try:
        from visual_references import suggest_graphics_for_beat
        suggestions = suggest_graphics_for_beat(narration, beat_index, topic, "code-first")
        top = suggestions[0] if suggestions else {"type": "title", "confidence": 0.5}
        return _build_graphic_spec(top["type"], narration, beat_index, top.get("pattern", {}), topic=topic)
    except Exception as e:
        print(f"visual_references failed: {e}, falling back to basic picker")
        return _pick_graphic_type_basic(narration, beat_index)


def _pick_graphic_type_basic(narration: str, beat_index: int):
    """Fallback basic graphic type picker."""
    narration_lower = narration.lower()
    
    # Terminal for code/command/debug content
    if any(kw in narration_lower for kw in ["command", "terminal", "code", "function", "script", "debug", "error", "log", "output", "run", "execute", "type", "type:", "print", "console", "implement", "implementation", "class", "def ", "import ", "python", "rate_limiter", ".py"]):
        return _generate_terminal_from_narration(narration)
    
    # Counter for numbers/metrics
    if any(kw in narration_lower for kw in ["percent", "%", "million", "billion", "thousand", "count", "total", "number", "metric", "statistic", "data shows", "research shows", "tokens per second", "per second", "capacity", "burst"]):
        return {"type": "counter", "value": 1000000, "prefix": "", "suffix": "", "label": "Total"}
    
    # Bars for comparisons
    if any(kw in narration_lower for kw in ["compare", "versus", "vs", "faster", "slower", "better", "worse", "improved", "reduced", "increased", "before", "after", "protects", "handles"]):
        return {"type": "bars", "items": [{"label": "Without", "value": 100}, {"label": "With Limiter", "value": 50}]}
    
    # Line chart for trends over time
    if any(kw in narration_lower for kw in ["trend", "over time", "growth", "decline", "timeline", "history", "monthly", "yearly", "daily", "refills", "refill", "smoothly", "spikes", "traffic"]):
        return {"type": "line", "series": [{"label": "Tokens", "values": [20, 18, 15, 12, 10, 8, 10, 15, 20]}]}
    
    # Title for section headers
    if any(kw in narration_lower for kw in ["chapter", "section", "part", "step", "phase", "stage", "algorithm", "introduction", "overview", "summary", "conclusion"]):
        return {"type": "title", "text": "Token Bucket", "sub": "Rate Limiting"}
    
    # List for multiple items
    if any(kw in narration_lower for kw in ["first", "second", "third", "list", "items", "steps", "phases", "options", "choices", "benefits", "features"]):
        return {"type": "list", "items": ["Protects API", "Handles bursts", "Smooth traffic", "Easy to implement"]}
    
    # Default: architecture diagram (boxes and arrows)
    return {"type": "title", "text": "Rate Limiter", "sub": "System Design"}


def _generate_terminal_from_narration(narration: str) -> dict:
    """Generate a realistic terminal session from the narration content."""
    import re
    
    # Extract code blocks or commands from narration
    code_blocks = re.findall(r'`([^`]+)`', narration)
    code_lines = re.findall(r'(?:^|\n)\s*([\$#>]\s*.+)', narration)
    
    lines = []
    
    # If we found explicit commands in narration, use them
    if code_blocks:
        for block in code_blocks[:3]:
            lines.append({"text": f"$ {block.strip()}", "kind": "cmd"})
            lines.append({"text": "✓ Command executed", "kind": "ok"})
    elif code_lines:
        for line in code_lines[:4]:
            text = line.strip()
            if text.startswith(('$', '>', '#')):
                lines.append({"text": text, "kind": "cmd"})
            else:
                lines.append({"text": text, "kind": "out"})
    else:
        # Generate contextual terminal based on narration keywords
        narration_lower = narration.lower()
        if "python" in narration.lower() or ".py" in narration.lower():
            lines = [
                {"text": "$ python3 rate_limiter.py", "kind": "cmd"},
                {"text": "🔧 Initializing TokenBucket(100, 10/sec)...", "kind": "out"},
                {"text": "✓ Bucket initialized: 100 tokens, 10/sec refill", "kind": "ok"},
                {"text": "$ python3 -c 'import rate_limiter; rl=rate_limiter.TokenBucket(100,10); [rl.consume() for _ in range(5)]'", "kind": "cmd"},
                {"text": "[True, True, True, True, True]", "kind": "out"},
            ]
        elif "redis" in narration_lower or "zadd" in narration_lower or "zremrangebyscore" in narration_lower or "zcard" in narration_lower:
            lines = [
                {"text": "$ redis-cli", "kind": "cmd"},
                {"text": "127.0.0.1:6379> ZADD rate_limit:user123 1704067200 req1", "kind": "cmd"},
                {"text": "(integer) 1", "kind": "out"},
                {"text": "127.0.0.1:6379> ZREMRANGEBYSCORE rate_limit:user123 -inf 1704066600", "kind": "cmd"},
                {"text": "(integer) 0", "kind": "out"},
                {"text": "127.0.0.1:6379> ZCARD rate_limit:user123", "kind": "cmd"},
                {"text": "(integer) 1", "kind": "out"},
            ]
        elif "lua" in narration_lower or "eval" in narration_lower or "script" in narration_lower:
            lines = [
                {"text": "$ redis-cli EVAL \"local count = redis.call('ZADD', KEYS[1], ARGV[1], ARGV[2]) redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', ARGV[3]) return redis.call('ZCARD', KEYS[1])\" 1 rate_limit:user123 $(date +%s) $(($(date +%s) - 60))", "kind": "cmd"},
                {"text": "(integer) 1", "kind": "out"},
                {"text": "$ redis-cli EVAL \"local n = redis.call('ZCARD', KEYS[1]) if n > tonumber(ARGV[1]) then return 0 else redis.call('ZADD', KEYS[1], ARGV[2], ARGV[3]) return 1 end\" 1 rate_limit:user123 100 $(date +%s)", "kind": "cmd"},
                {"text": "(integer) 1", "kind": "out"},
            ]
        elif "eval" in narration_lower:
            lines = [
                {"text": "$ redis-cli EVAL \"return redis.call('SET', KEYS[1], ARGV[1])\" 1 mykey value", "kind": "cmd"},
                {"text": "OK", "kind": "out"},
            ]
        elif "docker" in narration_lower:
            lines = [
                {"text": "$ docker build -t rate-limiter .", "kind": "cmd"},
                {"text": "Sending build context...", "kind": "out"},
                {"text": "Step 1/5 : FROM python:3.11-slim", "kind": "out"},
                {"text": "✓ Image built: rate-limiter:latest", "kind": "ok"},
            ]
        elif "test" in narration_lower or "pytest" in narration_lower:
            lines = [
                {"text": "$ pytest tests/ -v", "kind": "cmd"},
                {"text": "tests/test_rate_limiter.py::test_token_bucket PASSED", "kind": "ok"},
                {"text": "tests/test_rate_limiter.py::test_sliding_window PASSED", "kind": "ok"},
                {"text": "================ 2 passed in 0.23s ==================", "kind": "out"},
            ]
        else:
            # Generic development terminal
            lines = [
                {"text": "$ git status", "kind": "cmd"},
                {"text": "On branch main\nChanges not staged for commit:\n  modified:   rate_limiter.py", "kind": "out"},
                {"text": "$ python -m pytest -xvs", "kind": "cmd"},
                {"text": "✓ All tests passed", "kind": "ok"},
            ]
    
    return {"type": "terminal", "title": "terminal", "lines": lines}


def _build_graphic_spec(gtype: str, narration: str, beat_index: int, pattern: dict, topic: str = "") -> dict:
    """Build a complete graphic spec for the given type, grounded in the beat's narration where possible."""
    narration_lower = narration.lower()
    
    # Extract numbers from narration for dynamic values
    import re
    numbers = re.findall(r'\b\d+(?:,\d{3})*(?:\.\d+)?\b', narration)
    nums = [float(n.replace(',', '')) for n in numbers] if numbers else [100]
    primary_num = nums[0] if nums else 100
    
    # Extract labels from narration
    labels = re.findall(r'\b(?:without|with|before|after|old|new|current|proposed)\s+(\w+)', narration.lower())

    # Narration-grounded overrides (collage.py owns the text -> panel extraction).
    if gtype == "collage":
        try:
            from collage import build_collage
            return build_collage(narration, topic, beat_index)
        except Exception as e:
            print("collage build failed:", e)
    grounded_nums = []
    clauses: list[str] = []
    try:
        from collage import extract_numbers, _clauses, _trim
        grounded_nums = extract_numbers(narration, topic)
        clauses = _clauses(narration)
    except Exception:
        pass
    if gtype == "counter" and grounded_nums:
        top = max(grounded_nums, key=lambda n: abs(n["value"]))
        return {"type": "counter", "value": top["value"], "prefix": top.get("prefix", ""),
                "suffix": top.get("suffix", ""), "decimals": top.get("decimals", 0), "label": top["label"],
                "panels": [{"kind": "counter", "value": top["value"], "label": _trim(top["label"], 42),
                            "prefix": top.get("prefix", ""), "suffix": top.get("suffix", ""),
                            "decimals": top.get("decimals", 0)}]}
    if gtype == "list" and len(clauses) >= 2:
        return {"type": "list", "title": _trim(topic, 32) or "Key points", "items": clauses[:4],
                "panels": [{"kind": "list", "items": clauses[:4], "title": _trim(topic, 32) or "Key points"}]}
    if gtype == "quote" and clauses:
        best = max(clauses[:4], key=lambda p: min(len(p), 70))
        return {"type": "quote", "text": _trim(best, 120), "by": _trim(topic, 40) or "From the script",
                "panels": [{"kind": "quote", "text": _trim(best, 120), "by": _trim(topic, 40) or "From the script"}]}
    if gtype == "stats" and len(grounded_nums) >= 2:
        items = [{"value": n["value"], "label": n["label"], "prefix": n.get("prefix", ""), "suffix": n.get("suffix", "")}
                 for n in sorted(grounded_nums, key=lambda n: -abs(n["value"]))[:3]]
        return {"type": "stats", "title": _trim(topic, 32) or "By the numbers",
                "items": items,
                "panels": [{"kind": "stats", "items": items,
                            "title": _trim(topic, 32) or "By the numbers"}]}
    if gtype == "title" and topic:
        return {"type": "title", "text": _trim(topic, 42), "sub": _trim(" ".join(clauses[:1]) or "", 48),
                "panels": [{"kind": "title", "text": _trim(topic, 42), "sub": _trim(" ".join(clauses[:1]) or "", 48)}]}
    
    specs = {
        "terminal": _generate_terminal_from_narration(narration),
        "counter": {
            "type": "counter",
            "value": int(primary_num) if primary_num > 0 else 1000000,
            "prefix": "",
            "suffix": "",
            "label": "Total Requests",
            "decimals": 0
        },
        "bars": {
            "type": "bars",
            "title": "Comparison",
            "prefix": "",
            "suffix": "",
            "items": [
                {"label": "Without Limiter", "value": 100},
                {"label": "With Rate Limiter", "value": 30}
            ],
            "highlight": 1
        },
        "versus": {
            "type": "versus",
            "title": "Comparison",
            "left": {"label": "Fixed Window", "value": 200, "sub": "2x quota at boundary"},
            "right": {"label": "Sliding Window", "value": 100, "sub": "Accurate limiting"}
        },
        "line": {
            "type": "line",
            "title": "Token Refill Rate",
            "series": [
                {"label": "Tokens Available", "values": [20, 18, 15, 12, 10, 8, 10, 15, 20, 18, 15]}
            ],
            "x_labels": ["0s", "1s", "2s", "3s", "4s", "5s", "6s", "7s", "8s", "9s", "10s"]
        },
        "title": {
            "type": "title",
            "text": "Token Bucket Algorithm",
            "sub": "Rate Limiting Fundamentals"
        },
        "list": {
            "type": "list",
            "title": "Key Benefits",
            "items": ["Prevents abuse", "Handles bursts", "Smooths traffic", "Easy to implement"]
        },
        "counter": {
            "type": "counter",
            "value": 1000000,
            "prefix": "",
            "suffix": "",
            "label": "Total"
        },
        "flow": {
            "type": "flow",
            "title": "Request Flow",
            "steps": ["Request arrives", "Check bucket", "Consume token", "Allow/Reject", "Refill over time"]
        },
        "versus": {
            "type": "versus",
            "title": "Fixed vs Sliding",
            "left": {"label": "Fixed Window", "value": 200, "sub": "Boundary exploit"},
            "right": {"label": "Sliding Window", "value": 100, "sub": "Accurate limit"}
        },
        "percent": {
            "type": "percent",
            "value": 100,
            "label": "Accuracy"
        },
        "pie": {
            "type": "pie",
            "title": "Traffic Distribution",
            "items": [
                {"label": "Allowed", "value": 85},
                {"label": "Rate Limited", "value": 15}
            ]
        },
        "timeline": {
            "type": "timeline",
            "title": "Request Timeline",
            "events": [
                {"date": "0.0s", "label": "Request arrives"},
                {"date": "0.1s", "label": "Token check"},
                {"date": "0.2s", "label": "Allow/Deny"},
                {"date": "1.0s", "label": "Token refill"}
            ]
        },
        "flow": {
            "type": "flow",
            "title": "Request Pipeline",
            "steps": ["Ingress", "Rate Limit", "Auth", "Process", "Response"]
        },
        "quote": {
            "type": "quote",
            "text": "Rate limiters are the shield between your API and chaos",
            "by": "System Design Principle"
        },
        "stats": {
            "type": "stats",
            "title": "Key Metrics",
            "items": [
                {"value": 10000, "label": "Req/sec", "prefix": "", "suffix": ""},
                {"value": 99.9, "label": "Uptime %", "prefix": "", "suffix": ""},
                {"value": 5, "label": "Latency ms", "prefix": "", "suffix": ""}
            ]
        },
        "myth": {
            "type": "myth",
            "myth": "Fixed window counters are enough for rate limiting",
            "fact": "Attackers exploit clock boundaries to double your quota"
        },
        "people": {
            "type": "people",
            "value": 85,
            "total": 100,
            "label": "Developers who hit this bug"
        },
        "chat": {
            "type": "chat",
            "title": "Debug Session",
            "messages": [
                {"from": "me", "text": "Why is my API slow?"},
                {"from": "them", "text": "Check your rate limiter..."}
            ]
        },
        "kinetic": {
            "type": "kinetic",
            "words": ["TOKEN", "BUCKET", "ALGORITHM"]
        },
        "gauge": {
            "type": "gauge",
            "value": 75,
            "min": 0,
            "max": 100,
            "label": "Bucket Fill",
            "suffix": "%"
        },
        "map": {
            "type": "map",
            "title": "Global Deployment",
            "countries": ["US", "EU", "APAC"],
            "label": "Edge Locations"
        },
        "icons": {
            "type": "icons",
            "title": "Components",
            "items": [
                {"icon": "shield", "label": "Protection"},
                {"icon": "zap", "label": "Speed"},
                {"icon": "database", "label": "Redis"},
                {"icon": "code", "label": "Logic"}
            ]
        }
    }
    
    return specs.get(gtype, {"type": "title", "text": "Rate Limiter", "sub": "System Design"})


def image_prompt(prompt, style, framing):
    """The picture prompt for a card style (look first, card's own finish), or None for any other style."""
    if not enabled():
        return None
    for c in cards():
        look = c["image_style"]
        if look in (style or ""):
            extra = (style or "").replace(look, "").strip(" .")
            parts = [look, str(prompt).strip(" ."), extra, framing, c["image_finish"]]
            return ". ".join(p for p in parts if p) + "."
    return None


def of(t):
    """The card a saved timeline was built with."""
    return get(((t or {}).get("style") or {}).get("learned"))


def director_brief(spec):
    c = get((spec or {}).get("style_preset"))
    if not c:
        return ""
    d = c["director"]

    def lines(key):
        return "".join("\n  - " + x for x in d[key])

    return ("\nSTYLE RULES for '%s'. The look is fixed. Direct the story, shots and rhythm inside these rules.\n"
            "Essence: %s\nNever: %s\nCamera: %s\nAllowed camera words: %s\nSound: %s\nPace: %s\n"
            "Native moves (use at least two that fit, the strongest at the peak, and name it in that shot's reason):%s\n"
            "Possible structures (invent your own if the topic asks for it):%s\nPossible openings:%s\nPossible endings:%s\n\n"
            % (c["name"], d["essence"], d["never"], d["camera"], d["camera_words"], d["sound"], d["pace"],
               lines("moves"), lines("structures"), lines("openings"), lines("endings")))


def director_spec(t, spec):
    c = of(t)
    if c and not (spec or {}).get("director_style"):
        return dict(spec or {}, director_style=c["director_style"])
    return spec


def filter_layers(t, layers):
    c = of(t)
    if not c:
        return layers
    off = set(c["layers_off"])
    return [x for x in layers if x.get("kind") not in off]


def camera_style(t, base):
    c = of(t)
    if not c:
        return base
    k = c["camera_style"]
    out = dict(base, name=c["id"], blurb=c["name"] + " camera", base=list(k["base"]), amp_mul=k["amp_mul"],
               whips=k["whips"], last=k["last"], truck_every=k["truck_every"], truck_phase=1)
    if not k.get("orbit"):
        out.update(orbit_every=10 ** 6, orbit_phase=-1)
    return out


def transition(t, ty, du, sentence_end, n):
    c = of(t)
    if not c or str(ty).startswith("whip"):
        return ty, du
    k = c["transitions"]
    pick = k["sentence"][n % len(k["sentence"])] if sentence_end else k["mid"]
    return pick[0], pick[1]


def transition_role(t, ty):
    c = of(t)
    return c["sounds"]["on_transition"].get(ty) if c else None


def sound_opts(root, cid, role):
    c = get(cid)
    if not c:
        return None
    out = []
    for name, vol in c["sounds"]["roles"].get(role) or []:
        rel = "library/sfx/clips/" + name
        if os.path.exists(os.path.join(root, "media", rel)):
            out.append((rel, vol))
    return out or None


def sound_cap(t, dur, default):
    c = of(t)
    return max(2, int(dur / c["sounds"]["every"])) if c else default


def card_for_project(pid):
    try:
        import timeline as TL
        return of(json.load(open(os.path.join(TL.project_dir(pid), "timeline.json"))))
    except Exception:
        return None
