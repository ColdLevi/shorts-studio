#!/usr/bin/env python3
"""
Visual Reference System: Sources real-world video examples and extracts visual styles
for the director to reference. Inspired by how top creators study successful videos.

Usage:
  python tools/visual_references.py --topic "rate limiter" --style code-first
  python tools/visual_references.py --url "https://youtu.be/..." --analyze
"""
import json, os, re, sys, subprocess, time, random
from pathlib import Path
from typing import Dict, List, Optional, Any

ROOT = Path(__file__).parent.parent
MEDIA = ROOT / "media"
REFERENCE_DIR = MEDIA / "visual_references"
REFERENCE_DIR.mkdir(parents=True, exist_ok=True)

# Curated database of high-performing technical/educational video references
# Each entry: visual style cues, pacing, graphic approaches that work
VISUAL_REFERENCES = {
    "code-first": {
        "channels": [
            "Fireship", "Low Level Learning", "Primagen", "ThePrimeagen",
            "NetworkChuck", "Hussein Nasser", "ArjanCodes", "Anthony Shaw"
        ],
        "visual_patterns": {
            "terminal_demo": {
                "description": "Live coding in terminal with syntax highlighting, cursor animation",
                "best_for": ["code walkthrough", "implementation", "debugging", "command demo", "python", "script", "run", "execute", "cli", "command line"],
                "duration_per_beat": 4.0,
                "camera": "locked_terminal",
                "graphics": ["terminal", "title", "list"]
            },
            "architecture_diagram": {
                "description": "Animated boxes/arrows building system diagram step by step",
                "best_for": ["system design", "data flow", "microservices", "components"],
                "duration_per_beat": 5.0,
                "camera": "slow_push_in",
                "graphics": ["flow", "timeline", "versus", "icons"]
            },
            "algorithm_animation": {
                "description": "Step-by-step visualization of algorithm execution",
                "best_for": ["sorting", "tree traversal", "graph search", "rate limiting", "rate limiter", "rate limit", "caching", "token bucket", "leaky bucket", "sliding window", "fixed window"],
                "duration_per_beat": 4.5,
                "camera": "locked_isometric",
                "graphics": ["line", "bars", "counter", "title", "list"]
            },
            "data_visualization": {
                "description": "Animated charts that build themselves with live labels",
                "best_for": ["benchmarks", "comparisons", "trends", "metrics", "percentages", "throughput", "latency", "throughput", "capacity", "burst", "refill", "tokens per second"],
                "duration_per_beat": 4.0,
                "camera": "locked",
                "graphics": ["line", "bars", "pie", "percent", "gauge", "stats"]
            },
            "code_diff": {
                "description": "Before/after code with animated highlights and inline comments",
                "best_for": ["refactoring", "bug fixes", "optimization", "before/after"],
                "duration_per_beat": 3.5,
                "camera": "locked_terminal",
                "graphics": ["terminal", "title", "list", "versus"]
            },
            "live_dashboard": {
                "description": "Real-time updating metrics, logs, and status panels",
                "best_for": ["monitoring", "observability", "incidents", "performance"],
                "duration_per_beat": 4.0,
                "camera": "locked",
                "graphics": ["stats", "gauge", "counter", "timeline", "icons"]
            },
            "api_middleware": {
                "description": "API gateway, middleware, rate limiting, authentication visualization",
                "best_for": ["api gateway", "middleware", "rate limiter", "rate limit", "authentication", "authorization", "api key", "throttling", "quotas", "ddos protection"],
                "duration_per_beat": 4.0,
                "camera": "locked_isometric",
                "graphics": ["flow", "versus", "gauge", "counter", "terminal", "flow", "icons"]
            }
        },
        "pacing": {
            "hook": 3.0,
            "explanation": 4.5,
            "demo": 4.0,
            "code": 3.5,
            "summary": 3.0
        },
        "transitions": ["cut", "fade", "push-through"],
        "camera_style": "locked_isometric"
    },
    "incident-postmortem": {
        "channels": [
            "Beyond Root Cause", "Netflix Tech Blog", "Uber Engineering",
            "Google Cloud", "AWS Events", "Datadog", "Honeycomb"
        ],
        "visual_patterns": {
            "timeline_reconstruction": {
                "description": "Animated timeline showing cascade of events with timestamps",
                "best_for": ["incident timeline", "cascade visualization", "root cause chain"],
                "duration_per_beat": 5.0,
                "camera": "slow_track",
                "graphics": ["timeline", "flow", "versus", "map"]
            },
            "distributed_trace": {
                "description": "Waterfall view of service calls with latency and errors",
                "best_for": ["microservices debugging", "latency analysis", "error propagation"],
                "duration_per_beat": 4.5,
                "camera": "locked",
                "graphics": ["timeline", "network", "line", "stats"]
            },
            "dashboard_correlation": {
                "description": "Multiple metric panels aligned to incident timeline",
                "best_for": ["CPU/memory", "latency/error rate", "throughput", "capacity"],
                "duration_per_beat": 4.0,
                "camera": "locked",
                "graphics": ["stats", "gauge", "line", "timeline"]
            },
            "architecture_topology": {
                "description": "Service mesh with blast radius highlighting",
                "best_for": ["failure domains", "dependencies", "blast radius", "recovery"],
                "duration_per_beat": 5.0,
                "camera": "slow_push_in",
                "graphics": ["network", "map", "icons", "flow"]
            },
            "fix_deployment": {
                "description": "Canary → rollout → recovery metrics animation",
                "best_for": ["fix validation", "gradual rollout", "metrics recovery"],
                "duration_per_beat": 3.5,
                "camera": "locked",
                "graphics": ["timeline", "stats", "gauge", "percent"]
            }
        },
        "pacing": {
            "hook": 3.5,
            "incident": 5.0,
            "analysis": 4.5,
            "root_cause": 5.0,
            "fix": 4.0,
            "prevention": 4.0
        },
        "transitions": ["cut", "dissolve", "push-through"],
        "camera_style": "documentary_locked"
    },
    "explainer": {
        "channels": [
            "Kurzgesagt", "Veritasium", "Mark Rober", "Steve Mould",
            "3Blue1Brown", "MinutePhysics", "SmarterEveryDay"
        ],
        "visual_patterns": {
            "concept_breakdown": {
                "description": "Animated metaphor + concrete example + technical detail",
                "best_for": ["abstract concepts", "physics", "math", "algorithms"],
                "duration_per_beat": 5.0,
                "camera": "smooth_track",
                "graphics": ["title", "icons", "flow", "versus", "myth"]
            },
            "step_by_step": {
                "description": "Numbered steps with kinetic reveal, each building on previous",
                "best_for": ["tutorials", "processes", "workflows", "checklists"],
                "duration_per_beat": 4.0,
                "camera": "locked",
                "graphics": ["list", "flow", "timeline", "kinetic"]
            },
            "comparison": {
                "description": "Side-by-side animated comparison with metrics",
                "best_for": ["vs", "before/after", "trade-offs", "decisions"],
                "duration_per_beat": 4.5,
                "camera": "locked",
                "graphics": ["versus", "stats", "gauge", "percent", "pie"]
            },
            "data_story": {
                "description": "Narrative driven by animated data visualization",
                "best_for": ["trends", "scale", "impact", "growth", "patterns"],
                "duration_per_beat": 4.5,
                "camera": "slow_push_in",
                "graphics": ["line", "bars", "pie", "map", "stats", "people"]
            }
        },
        "pacing": {
            "hook": 3.0,
            "concept": 5.0,
            "example": 4.5,
            "deep_dive": 5.0,
            "summary": 3.5
        },
        "transitions": ["cut", "dissolve", "push-through", "morph"],
        "camera_style": "cinematic_smooth"
    }
}

# Per-topic visual inspiration database
TOPIC_INSPIRATIONS = {
    "rate limiter": {
        "visual_metaphors": [
            "token bucket filling/draining",
            "traffic light (green/yellow/red)",
            "water bucket with hole",
            "turnstile at stadium",
            "API shield blocking attacks"
        ],
        "key_visuals": [
            "token bucket animation",
            "sliding window timeline",
            "fixed vs sliding comparison",
            "Redis ZADD visualization",
            "429 response with retry-after"
        ],
        "reference_videos": [
            "https://youtu.be/... (Fireship: Rate Limiting)",
            "https://youtu.be/... (System Design: Rate Limiting)"
        ]
    },
    "algorithm": {
        "visual_metaphors": [
            "array as row of boxes",
            "tree as branching structure",
            "graph as nodes/edges",
            "pointer as moving arrow",
            "partition as dividing line"
        ],
        "key_visuals": [
            "step-by-step execution",
            "pointer movement",
            "partition visualization",
            "recursion stack",
            "complexity comparison"
        ]
    },
    "distributed systems": {
        "visual_metaphors": [
            "services as connected nodes",
            "messages as flowing packets",
            "consensus as voting",
            "partition as severed cables",
            "replication as mirroring"
        ],
        "key_visuals": [
            "service mesh topology",
            "message flow animation",
            "consensus rounds",
            "leader election",
            "failure detection"
        ]
    },
    "database": {
        "visual_metaphors": [
            "B-tree as layered pages",
            "index as book index",
            "transaction as atomic bundle",
            "lock as physical lock",
            "replication as conveyor belt"
        ],
        "key_visuals": [
            "B-tree insertion",
            "index lookup path",
            "transaction timeline",
            "lock contention",
            "replication lag"
        ]
    },
    "microservices": {
        "visual_metaphors": [
            "services as independent containers",
            "API gateway as traffic cop",
            "circuit breaker as electrical breaker",
            "saga as choreographed dance",
            "event bus as nervous system"
        ],
        "key_visuals": [
            "service mesh",
            "circuit breaker states",
            "saga orchestration",
            "event flow",
            "deployment pipeline"
        ]
    }
}


def load_reference_db() -> Dict:
    """Load or create the visual reference database."""
    db_path = REFERENCE_DIR / "references.json"
    if db_path.exists():
        return json.load(open(db_path))
    return {}


def save_reference_db(db: Dict):
    """Save the visual reference database."""
    db_path = REFERENCE_DIR / "references.json"
    json.dump(db, open(db_path, "w"), indent=2)


def get_style_references(style: str) -> Dict:
    """Get visual reference patterns for a style."""
    return VISUAL_REFERENCES.get(style, VISUAL_REFERENCES["code-first"])


def get_topic_inspiration(topic: str) -> Dict:
    """Get visual inspiration for a specific topic."""
    topic_lower = topic.lower()
    for key, insp in TOPIC_INSPIRATIONS.items():
        if key in topic_lower:
            return insp
    # Default to algorithm inspiration for technical topics
    return TOPIC_INSPIRATIONS["algorithm"]


def analyze_topic(topic: str, style: str = "code-first") -> Dict:
    """Comprehensive analysis of topic for visual planning."""
    style_refs = get_style_references(style)
    topic_insp = get_topic_inspiration(topic)
    
    # Find best matching visual patterns
    patterns = style_refs.get("visual_patterns", {})
    best_patterns = []
    
    topic_lower = topic.lower()
    for pattern_name, pattern_info in patterns.items():
        score = 0
        for keyword in pattern_info["best_for"]:
            if keyword.lower() in topic_lower:
                score += 2
        # Boost for topic-specific inspiration
        for visual in topic_insp.get("key_visuals", []):
            for keyword in pattern_info["best_for"]:
                if keyword.lower() in visual.lower():
                    score += 1
        if score > 0:
            best_patterns.append({
                "pattern": pattern_name,
                "score": score,
                "info": pattern_info
            })
    
    best_patterns.sort(key=lambda x: -x["score"])
    
    return {
        "topic": topic,
        "style": style,
        "recommended_patterns": best_patterns[:3],
        "topic_inspiration": topic_insp,
        "pacing": style_refs.get("pacing", {}),
        "transitions": style_refs.get("transitions", ["cut", "fade"]),
        "camera_style": style_refs.get("camera_style", "locked"),
        "channels_to_study": style_refs.get("channels", [])
    }


# Global state to track used graphic types across beats
_USED_GRAPHIC_TYPES = set()
_BEAT_GRAPHIC_HISTORY = []
_VIDEO_SEED = None  # Per-video seed for consistent but varied results


def reset_graphic_history(seed: int = None):
    """Reset the global graphic history (call at start of new video)."""
    global _USED_GRAPHIC_TYPES, _BEAT_GRAPHIC_HISTORY, _VIDEO_SEED
    _USED_GRAPHIC_TYPES = set()
    _BEAT_GRAPHIC_HISTORY = []
    _VIDEO_SEED = seed if seed is not None else int(time.time() * 1000) % 1000000


def _rng_for_video() -> random.Random:
    """Get a seeded random generator for this video."""
    global _VIDEO_SEED
    return random.Random(_VIDEO_SEED)


def suggest_graphics_for_beat(narration: str, beat_index: int, topic: str, style: str = "code-first") -> List[Dict]:
    """Suggest the best graphic types for a specific beat based on narration content.
    
    Enforces diversity by penalizing already-used graphic types, with creative variation.
    """
    global _USED_GRAPHIC_TYPES, _BEAT_GRAPHIC_HISTORY
    
    # Reset history at beat 0 (new video)
    if beat_index == 0:
        reset_graphic_history()
    
    analysis = analyze_topic(topic, style)
    patterns = {p["pattern"]: p["info"] for p in analysis["recommended_patterns"]}
    
    # If no patterns matched, use all patterns for the style
    if not patterns:
        style_refs = get_style_references(style)
        patterns = style_refs.get("visual_patterns", {})
    
    narration_lower = narration.lower()
    suggestions = []
    
    # Score each graphic type based on narration content
    graphic_scores = {}
    rng = _rng_for_video()
    
    # ==================== SPECIFIC CONCEPT MAPPINGS ====================
    # These high-specificity mappings ensure the RIGHT visual for the concept
    
    # TOKEN BUCKET / RATE LIMITING CONCEPTS
    if any(kw in narration_lower for kw in ["token bucket", "token bucket", "bucket holds", "bucket holds", "bucket refill", "refills at", "refills at", "tokens per second", "per second", "refill rate", "refill rate", "bucket capacity", "bucket capacity", "burst capacity", "burst capacity", "10 tokens", "10 tokens", "100 tokens", "100 tokens"]):
        graphic_scores["gauge"] = 25  # Bucket visualization is perfect for token bucket
        graphic_scores["gauge"] = max(graphic_scores.get("gauge", 0), 25)
    
    if any(kw in narration_lower for kw in ["refill", "refills", "refills at", "refill rate", "refill rate", "tokens per second", "per second", "10 per second", "10 tokens", "refill rate"]):
        graphic_scores["gauge"] = max(graphic_scores.get("gauge", 0), 20)
        graphic_scores["line"] = max(graphic_scores.get("line", 0), 15)  # Refill rate over time
    
    if any(kw in narration_lower for kw in ["token bucket", "bucket holds", "bucket holds", "bucket capacity", "bucket capacity", "100 tokens", "200 tokens", "50 tokens"]):
        graphic_scores["gauge"] = max(graphic_scores.get("gauge", 0), 25)
    
    # REDIS / SORTED SET COMMANDS
    if any(kw in narration_lower for kw in ["redis", "zadd", "zremrangebyscore", "zcard", "zrange", "zscore", "zrank", "sorted set", "sorted set", "zrem", "zincrby", "zunionstore", "zinterstore"]):
        graphic_scores["terminal"] = 25
    
    # ATOMIC OPERATIONS / THREAD SAFETY
    if any(kw in narration_lower for kw in ["atomic", "atomic counter", "atomic integer", "atomicinteger", "atomic reference", "atomic reference", "thread safe", "thread safety", "thread-safe", "concurrent", "concurrency", "race condition", "race conditions", "mutex", "lock", "synchronized", "volatile"]):
        graphic_scores["terminal"] = 25
    
    # CONSUME METHOD / TOKEN CONSUMPTION
    if any(kw in narration_lower for kw in ["consume method", "consume method", "consume()", "consume(", "consume token", "consume token", "decrement", "decrements", "decrement", "atomically decrements", "atomically decrements"]):
        graphic_scores["terminal"] = 25
    
    # FIXED WINDOW vs SLIDING WINDOW
    if any(kw in narration_lower for kw in ["fixed window", "fixed window", "fixed-window", "fixed window counter", "window counter", "minute boundary", "clock boundary", "boundary", "minute boundary", "clock boundary", "boundary exploit", "boundary spike", "reset at", "resets at", "resets every", "minute reset"]):
        graphic_scores["versus"] = 20  # Fixed vs Sliding comparison
        graphic_scores["versus"] = max(graphic_scores.get("versus", 0), 20)
        graphic_scores["timeline"] = max(graphic_scores.get("timeline", 0), 15)
    
    if any(kw in narration_lower for kw in ["sliding window", "sliding window", "sliding window", "sliding window log", "sliding window algorithm", "sliding window log", "timestamp", "timestamps", "sorted set", "sorted set", "zadd", "zremrangebyscore", "sliding log", "sliding log"]):
        graphic_scores["timeline"] = 25
        graphic_scores["line"] = max(graphic_scores.get("line", 0), 20)
        graphic_scores["terminal"] = max(graphic_scores.get("terminal", 0), 15)
    
    # BURST / TRAFFIC SPIKES
    if any(kw in narration_lower for kw in ["burst", "burst capacity", "burst capacity", "traffic spike", "traffic spikes", "spike", "spikes", "traffic spike", "sudden burst", "sudden burst", "traffic burst"]):
        graphic_scores["gauge"] = max(graphic_scores.get("gauge", 0), 20)
        graphic_scores["line"] = max(graphic_scores.get("line", 0), 15)
    
    # TOKEN BUCKET SPECIFIC
    if any(kw in narration_lower for kw in ["token bucket", "token bucket", "bucket", "bucket holds", "bucket holds", "bucket refill", "refill rate", "refill rate", "tokens per second"]):
        graphic_scores["gauge"] = max(graphic_scores.get("gauge", 0), 25)
        graphic_scores["gauge"] = max(graphic_scores.get("gauge", 0), 25)
    
    # REDIS COMMANDS
    if any(kw in narration_lower for kw in ["redis", "zadd", "zremrangebyscore", "zcard", "zrange", "zscore", "zrank", "zrem", "zincrby", "sorted set", "sorted set", "zrem", "zincrby"]):
        graphic_scores["terminal"] = 25
    
    # HTTP 429 / RATE LIMIT EXCEEDED
    if any(kw in narration_lower for kw in ["429", "too many requests", "rate limit exceeded", "rate limit exceeded", "429", "rate limit", "throttle", "throttled"]):
        graphic_scores["terminal"] = 20
        graphic_scores["gauge"] = max(graphic_scores.get("gauge", 0), 15)
    
    # ATOMIC OPERATIONS
    if any(kw in narration_lower for kw in ["atomic", "atomic counter", "atomic integer", "atomicinteger", "atomic reference", "atomic reference", "thread safe", "thread safety", "thread-safe", "concurrent", "concurrency", "race condition", "race conditions", "mutex", "lock", "synchronized", "volatile"]):
        graphic_scores["terminal"] = 25
    
    # CONSUME METHOD
    if any(kw in narration_lower for kw in ["consume method", "consume method", "consume()", "consume(", "consume token", "consume token", "decrement", "decrements", "decrement", "atomically decrements", "atomically decrements"]):
        graphic_scores["terminal"] = 25
    
    # SLIDING WINDOW
    if any(kw in narration_lower for kw in ["sliding window", "sliding window", "sliding window log", "sliding window algorithm", "sliding log", "timestamp", "timestamps", "sorted set", "zadd", "zremrangebyscore", "sliding log"]):
        graphic_scores["timeline"] = 25
        graphic_scores["line"] = max(graphic_scores.get("line", 0), 20)
        graphic_scores["terminal"] = max(graphic_scores.get("terminal", 0), 15)
    
    # BURST / SPIKES
    if any(kw in narration_lower for kw in ["burst", "burst capacity", "burst capacity", "traffic spike", "traffic spikes", "spike", "spikes", "traffic spike", "sudden burst", "sudden burst", "traffic burst"]):
        graphic_scores["gauge"] = max(graphic_scores.get("gauge", 0), 20)
        graphic_scores["line"] = max(graphic_scores.get("line", 0), 15)
    
    # BOUNDARY / CLOCK BOUNDARY
    if any(kw in narration_lower for kw in ["clock boundary", "clock boundary", "minute boundary", "minute boundary", "boundary", "boundary exploit", "boundary spike", "reset at", "resets at", "minute reset", "minute start", "minute end"]):
        graphic_scores["versus"] = max(graphic_scores.get("versus", 0), 20)
        graphic_scores["timeline"] = max(graphic_scores.get("timeline", 0), 15)
    
    # ==================== GENERAL KEYWORD MAPPINGS (FALLBACK) ====================
    
    # Terminal: code, commands, implementation - FORCED for code-first style when code keywords detected
    is_code_content = any(kw in narration_lower for kw in ["code", "implement", "class", "def ", "function", "script", "python", "terminal", "command", "run", "execute", "debug", "error", "output", "print", "console", "import ", "def ", "class "])
    if is_code_content:
        graphic_scores["terminal"] = max(graphic_scores.get("terminal", 0), 20)  # FORCED maximum for code-first content
    
    # Counter: numbers, metrics, counts
    if any(kw in narration_lower for kw in ["percent", "%", "million", "billion", "thousand", "count", "total", "number", "metric", "tokens per second", "per second", "capacity", "burst", "requests", "rps", "throughput"]):
        graphic_scores["counter"] = max(graphic_scores.get("counter", 0), 6)
    
    # Counter: token bucket specific
    if any(kw in narration_lower for kw in ["counter", "token", "bucket", "capacity", "burst", "refill", "tokens", "tokens per second", "tokens per second", "per second"]):
        graphic_scores["counter"] = max(graphic_scores.get("counter", 0), 8)
        graphic_scores["gauge"] = max(graphic_scores.get("gauge", 0), 10)
    
    # Bars: comparisons
    if any(kw in narration_lower for kw in ["compare", "versus", "vs", "faster", "slower", "better", "worse", "improved", "reduced", "increased", "before", "after", "protects", "handles", "without", "with"]):
        graphic_scores["bars"] = 6
        graphic_scores["versus"] = max(graphic_scores.get("versus", 0), 7)
    
    # Line: trends, over time
    if any(kw in narration_lower for kw in ["trend", "over time", "growth", "decline", "timeline", "history", "refills", "refill", "smoothly", "spikes", "traffic", "over time", "growth", "daily", "monthly"]):
        graphic_scores["line"] = max(graphic_scores.get("line", 0), 6)
    
    # Title: section headers, concepts
    if any(kw in narration_lower for kw in ["algorithm", "introduction", "overview", "conclusion", "summary", "chapter", "section", "part", "step", "phase", "stage", "concept", "principle", "theory"]):
        graphic_scores["title"] = 5
        graphic_scores["kinetic"] = 4
    
    # List: multiple items, steps
    if any(kw in narration_lower for kw in ["first", "second", "third", "list", "items", "steps", "phases", "options", "choices", "benefits", "features", "steps", "phases"]):
        graphic_scores["list"] = 5
        graphic_scores["flow"] = 5
    
    # Counter: numbers
    if any(kw in narration_lower for kw in ["counter", "token", "bucket", "capacity", "burst", "refill", "tokens"]):
        graphic_scores["counter"] = max(graphic_scores.get("counter", 0), 8)
        graphic_scores["gauge"] = max(graphic_scores.get("gauge", 0), 10)
    
    # Flow: processes, steps, data flow
    if any(kw in narration_lower for kw in ["flow", "pipeline", "process", "step", "data flow", "request flow", "architecture", "system", "microservice", "service", "component", "flows", "passes", "goes through"]):
        graphic_scores["flow"] = 6
        graphic_scores["icons"] = 5
    
    # Versus: comparison
    if any(kw in narration_lower for kw in ["versus", "vs", "compare", "compared", "difference", "different", "better than", "worse than", "instead of", "rather than"]):
        graphic_scores["versus"] = max(graphic_scores.get("versus", 0), 7)
        graphic_scores["myth"] = 5
    
    # Percent: percentages, accuracy
    if any(kw in narration_lower for kw in ["percent", "%", "accuracy", "accurate", "rate", "ratio", "proportion", "success rate", "error rate", "hit rate"]):
        graphic_scores["percent"] = 6
        graphic_scores["pie"] = 4
    
    # Flow/Timeline: sequences, steps - reduced for code-first to let terminal dominate
    if any(kw in narration_lower for kw in ["step", "then", "next", "after", "before", "sequence", "order", "process", "workflow", "pipeline", "stages", "phases"]):
        graphic_scores["flow"] = 5
        graphic_scores["timeline"] = 5
    
    # Stats: multiple metrics
    if any(kw in narration_lower for kw in ["metrics", "statistics", "stats", "measurements", "data points", "multiple", "several metrics"]):
        graphic_scores["stats"] = 6
    
    # Gauge: capacity, limits, thresholds
    if any(kw in narration_lower for kw in ["limit", "threshold", "capacity", "maximum", "minimum", "range", "bound", "ceiling", "floor"]):
        graphic_scores["gauge"] = max(graphic_scores.get("gauge", 0), 5)
    
    # Map: geographic, distributed
    if any(kw in narration_lower for kw in ["region", "zone", "datacenter", "geographic", "global", "worldwide", "distributed", "location", "country", "city"]):
        graphic_scores["map"] = 5
    
    # Icons: features, benefits, components
    if any(kw in narration_lower for kw in ["feature", "benefit", "component", "module", "part", "element", "aspect", "characteristic", "property", "attribute"]):
        graphic_scores["icons"] = 5
    
    # Myth: misconceptions
    if any(kw in narration_lower for kw in ["myth", "misconception", "wrong", "incorrect", "common mistake", "people think", "believe", "assume", "actually", "reality", "truth"]):
        graphic_scores["myth"] = 7
    
    # People: scale, users
    if any(kw in narration_lower for kw in ["users", "people", "team", "engineers", "developers", "customers", "clients", "audience", "scale", "million users"]):
        graphic_scores["people"] = 4
    
    # Chat: conversations, interactions
    if any(kw in narration_lower for kw in ["chat", "message", "conversation", "dialogue", "interaction", "communicate", "talk", "discuss"]):
        graphic_scores["chat"] = 5
    
    # Kinetic: emphasis, impact
    if any(kw in narration_lower for kw in ["critical", "crucial", "key", "essential", "must", "never", "always", "important", "vital", "fundamental"]):
        graphic_scores["kinetic"] = 5
    
    # Gauge: capacity, limits
    if any(kw in narration_lower for kw in ["capacity", "limit", "threshold", "maximum", "minimum"]):
        graphic_scores["gauge"] = max(graphic_scores.get("gauge", 0), 5)
    
    # Stats: multiple metrics
    if any(kw in narration_lower for kw in ["metrics", "statistics", "stats", "measurements"]):
        graphic_scores["stats"] = 6
    
    # People: scale
    if any(kw in narration_lower for kw in ["users", "people", "team", "engineers", "developers", "customers", "million users"]):
        graphic_scores["people"] = 4
    
    # Chat: conversations
    if any(kw in narration_lower for kw in ["chat", "message", "conversation", "dialogue"]):
        graphic_scores["chat"] = 5
    
    # Kinetic: emphasis
    if any(kw in narration_lower for kw in ["critical", "crucial", "key", "essential", "must", "never", "always", "important", "vital", "fundamental"]):
        graphic_scores["kinetic"] = 5
    
    # Network: distributed systems
    if any(kw in narration_lower for kw in ["network", "distributed", "cluster", "node", "mesh"]):
        graphic_scores["network"] = 5
    
    # Timeline: chronological events
    if any(kw in narration_lower for kw in ["timeline", "chronological", "history", "evolution", "over years", "since", "from"]):
        graphic_scores["timeline"] = 6
    
    # Pie: proportions
    if any(kw in narration_lower for kw in ["proportion", "distribution", "breakdown", "split", "share"]):
        graphic_scores["pie"] = 5
    
    # Shrink/Crack/Cap/Printing: dramatic emphasis (Graphic3 types)
    if any(kw in narration_lower for kw in ["shrink", "collapse", "downsize", "reduce"]):
        graphic_scores["shrink"] = 5
    if any(kw in narration_lower for kw in ["crack", "break", "shatter", "fracture", "fail"]):
        graphic_scores["crack"] = 5
    if any(kw in narration_lower for kw in ["cap", "limit", "ceiling", "maximum", "cap at"]):
        graphic_scores["cap"] = 5
    if any(kw in narration_lower for kw in ["print", "output", "generate", "produce"]):
        graphic_scores["printing"] = 4
    
    # Apply diversity penalty: moderately penalize already-used types
    # EXCEPTION: terminal is never penalized in code-first style
    for gtype in _USED_GRAPHIC_TYPES:
        if gtype in graphic_scores and gtype != "terminal":
            graphic_scores[gtype] *= 0.3  # Moderate penalty for reuse (was 0.15)
    
    # Also penalize types used in recent beats (last 2 beats)
    recent_types = set()
    for hist in _BEAT_GRAPHIC_HISTORY[-2:]:
        recent_types.add(hist["type"])
    for gtype in recent_types:
        if gtype in graphic_scores and gtype != "terminal":
            graphic_scores[gtype] *= 0.6  # Light penalty for recent reuse (was 0.4)
    
    # Boost types that haven't been used yet
    all_possible = {"terminal", "counter", "bars", "versus", "line", "title", "list", "flow", "icons", "stats", "gauge", "pie", "timeline", "myth", "people", "chat", "kinetic", "gauge", "map", "icons", "network", "timeline", "percent", "people", "chat", "kinetic", "map", "shrink", "crack", "cap", "printing", "stats", "flow", "versus", "timeline", "pie", "gauge", "map", "network"}
    for gtype in all_possible:
        if gtype not in _USED_GRAPHIC_TYPES and gtype in graphic_scores:
            graphic_scores[gtype] *= 1.5  # Stronger boost for unused types (was 1.3)
    
    # Add creative variation: add random noise to scores (additive for more variation)
    for gtype in graphic_scores:
        graphic_scores[gtype] += rng.uniform(-2.5, 2.5)
    
    # Sort by score
    sorted_graphics = sorted(graphic_scores.items(), key=lambda x: -x[1])
    
    # Return top 3 with pattern info
    suggestions = []
    for graphic_type, score in sorted_graphics[:3]:
        pattern_info = None
        for pname, pinfo in patterns.items():
            if graphic_type in pinfo.get("graphics", []):
                pattern_info = {"pattern": pname, **pinfo}
                break
        suggestions.append({
            "type": graphic_type,
            "confidence": score / 10.0,  # No cap, allow >1.0 to show relative strength
            "pattern": pattern_info
        })
    
    # Track this beat's selection
    if suggestions:
        chosen = suggestions[0]["type"]
        _USED_GRAPHIC_TYPES.add(chosen)
        _BEAT_GRAPHIC_HISTORY.append({"beat": beat_index, "type": chosen, "narration": narration[:50]})
    
    # Ensure at least 3 suggestions with diversity
    fallback = ["terminal", "counter", "bars", "versus", "line", "flow", "title", "list", "icons", "stats", "gauge", "pie", "timeline", "myth", "people", "chat", "kinetic", "gauge", "map", "icons", "network", "shrink", "crack", "cap", "printing"]
    for fb in fallback:
        if len(suggestions) >= 3:
            break
        if not any(s["type"] == fb for s in suggestions):
            suggestions.append({"type": fb, "confidence": 0.3, "pattern": None})
    
    return suggestions[:3]


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Visual Reference System")
    parser.add_argument("--topic", help="Video topic")
    parser.add_argument("--style", default="code-first", help="Style: code-first, incident-postmortem, explainer")
    parser.add_argument("--narration", help="Specific beat narration to analyze")
    parser.add_argument("--beat-index", type=int, default=0, help="Beat index")
    parser.add_argument("--analyze", action="store_true", help="Full topic analysis")
    args = parser.parse_args()
    
    if args.analyze and args.topic:
        result = analyze_topic(args.topic, args.style)
        print(json.dumps(result, indent=2))
    elif args.narration and args.topic:
        result = suggest_graphics_for_beat(args.narration, args.beat_index, args.topic, args.style)
        print(json.dumps(result, indent=2))
    else:
        print("Usage: --topic TOPIC [--style STYLE] [--analyze | --narration NARRATION --beat-index N]")
        print("\nStyles: code-first, incident-postmortem, explainer")
        print("\nExample:")
        print('  python visual_references.py --topic "rate limiter" --style code-first --analyze')
        print('  python visual_references.py --topic "rate limiter" --narration "The token bucket algorithm uses a counter" --beat-index 1')


if __name__ == "__main__":
    main()