#!/usr/bin/env python3
"""Dynamic Micro-Pacing: content-type aware pause tuning for retention optimization.
Usage: from tools.pacing import get_pace_profile, apply_dynamic_pacing
"""
import re
import json
from typing import Dict, List, Tuple, Optional

# Content-type pace profiles (WPM, pause caps after .?! | ,;: | other)
# Based on analysis of top-performing content in each category
PACE_PROFILES = {
    "dev-educator": {
        "wpm": 145,
        "caps": (0.35, 0.20, 0.15),      # Measured, thoughtful pauses
        "breath_at_clauses": True,
        "pre_reveal_pause": 0.5,          # Pause before key insight
        "section_boundary_pause": 0.8,    # Longer pause at chapter boundaries
        "emphasis_boost": 1.2,            # Emphasized words get 20% more space
    },
    "explainer": {
        "wpm": 155,
        "caps": (0.30, 0.18, 0.13),      # Clear, instructional
        "breath_at_clauses": True,
        "pre_reveal_pause": 0.4,
        "section_boundary_pause": 0.6,
        "emphasis_boost": 1.15,
    },
    "storytelling": {
        "wpm": 135,
        "caps": (0.45, 0.25, 0.18),      # Natural, conversational
        "breath_at_clauses": True,
        "pre_reveal_pause": 0.6,
        "section_boundary_pause": 1.0,
        "emphasis_boost": 1.25,
    },
    "news": {
        "wpm": 175,
        "caps": (0.22, 0.14, 0.10),      # Fast, information-dense
        "breath_at_clauses": False,
        "pre_reveal_pause": 0.25,
        "section_boundary_pause": 0.4,
        "emphasis_boost": 1.1,
    },
    "hype": {
        "wpm": 185,
        "caps": (0.18, 0.12, 0.08),      # High energy, minimal pauses
        "breath_at_clauses": False,
        "pre_reveal_pause": 0.15,
        "section_boundary_pause": 0.3,
        "emphasis_boost": 1.05,
    },
    "documentary": {
        "wpm": 140,
        "caps": (0.40, 0.22, 0.16),      # Authoritative, spaced
        "breath_at_clauses": True,
        "pre_reveal_pause": 0.55,
        "section_boundary_pause": 0.9,
        "emphasis_boost": 1.2,
    },
    "incident-postmortem": {
        "wpm": 135,
        "caps": (0.50, 0.28, 0.20),      # Deliberate, evidence-paced
        "breath_at_clauses": True,
        "pre_reveal_pause": 0.7,
        "section_boundary_pause": 1.2,
        "emphasis_boost": 1.25,
    },
    # Default fallback
    "default": {
        "wpm": 150,
        "caps": (0.28, 0.16, 0.12),
        "breath_at_clauses": True,
        "pre_reveal_pause": 0.4,
        "section_boundary_pause": 0.6,
        "emphasis_boost": 1.15,
    },
}

# Content type detection keywords
CONTENT_TYPE_KEYWORDS = {
    "dev-educator": [
        "code", "function", "api", "database", "debug", "deploy", "git", "terminal",
        "server", "backend", "frontend", "framework", "library", "dependency", "build",
        "compile", "runtime", "memory", "performance", "optimization", "refactor",
        "architecture", "pattern", "anti-pattern", "best practice", "clean code",
        "technical debt", "legacy", "migration", "scalability", "reliability",
        "incident", "postmortem", "root cause", "observability", "monitoring",
        "developer", "engineer", "programmer", "coder", "software", "application",
    ],
    "explainer": [
        "how to", "tutorial", "guide", "step by step", "explained", "introduction",
        "basics", "fundamentals", "getting started", "learn", "understand",
        "concept", "principle", "theory", "example", "demo", "walkthrough",
    ],
    "storytelling": [
        "story", "journey", "experience", "lesson", "mistake", "failure", "success",
        "personal", "my first", "i remember", "years ago", "career", "life",
        "discovered", "realized", "changed", "transformed",
    ],
    "news": [
        "announced", "released", "launched", "update", "version", "breaking",
        "report", "study", "research", "survey", "statistics", "data shows",
        "according to", "experts say", "industry", "market", "trend",
    ],
    "hype": [
        "amazing", "incredible", "game changer", "revolutionary", "must see",
        "you won't believe", "secret", "hidden", "exposed", "truth", "shocking",
        "viral", "trending", "best ever", "worst ever", "insane", "crazy",
    ],
    "documentary": [
        "history", "documentary", "investigation", "deep dive", "analysis",
        "case study", "examine", "evidence", "proof", "revealed", "uncovered",
        "systematic", "comprehensive", "thorough", "detailed",
    ],
    "incident-postmortem": [
        "incident", "outage", "postmortem", "root cause", "rca", "blameless",
        "cascade", "blast radius", "retry storm", "circuit breaker", "exponential backoff",
        "distributed trace", "flame graph", "latency spike", "cpu spike", "memory leak",
        "pagerduty", "on-call", "alert", "downtime", "sla", "slo", "error budget",
        "observability", "datadog", "honeycomb", "jaeger", "zipkin", "tempo",
        "topology", "service mesh", "dependency", "blast radius", "failure domain",
        "recovery", "rollback", "canary", "hotfix", "post-incident", "action items",
        "prevention", "runbook", "escalation", "war room", "incident commander",
        "sre", "reliability", "availability", "durability", "consistency",
    ],
}


def detect_content_type(spec: dict, beats: list) -> str:
    """Detect content type from spec and beat narrations."""
    text = " ".join([
        spec.get("topic", ""),
        spec.get("title", ""),
        spec.get("style", ""),
    ] + [b.get("narration", "") for b in beats]).lower()
    
    scores = {}
    for ctype, keywords in CONTENT_TYPE_KEYWORDS.items():
        score = sum(1 for kw in keywords if kw in text)
        if score > 0:
            scores[ctype] = score
    
    if not scores:
        return "default"
    
    # Return highest scoring type
    return max(scores, key=scores.get)


def get_pace_profile(content_type: str) -> dict:
    """Get pace profile for content type."""
    return PACE_PROFILES.get(content_type, PACE_PROFILES["default"])


def apply_dynamic_pacing(words: list, beats: list, spec: dict, profile: dict = None) -> Tuple[list, float]:
    """
    Apply content-aware dynamic pacing to word timings.
    Returns (adjusted_words, new_total_duration).
    """
    if profile is None:
        content_type = detect_content_type(spec, beats)
        profile = get_pace_profile(content_type)
        print(f"🎯 Content type: {content_type} (WPM: {profile['wpm']})")
    
    caps = profile["caps"]
    pre_reveal = profile.get("pre_reveal_pause", 0.4)
    section_pause = profile.get("section_boundary_pause", 0.6)
    emphasis_boost = profile.get("emphasis_boost", 1.15)
    breath_at_clauses = profile.get("breath_at_clauses", True)
    
    # Detect clause boundaries (commas, semicolons, conjunctions)
    clause_markers = {",", ";", ":", "and", "but", "because", "so", "while", 
                      "which", "then", "yet", "or", "when", "where", "after",
                      "before", "until", "if", "since", "although", "though"}
    
    # Find section boundaries from beats
    section_starts = {b["start"] for b in beats if b.get("chapter") or b.get("is_section_start")}
    
    # Build pause adjustments
    cuts = []
    inserts = []
    
    for i in range(len(words) - 1):
        w = words[i]
        w_next = words[i + 1]
        
        a_end = float(w["end"])
        b_start = float(w_next["start"])
        nat_gap = max(0.0, b_start - a_end)
        
        # Determine base cap
        last_char = (w["word"] or "")[-1:]
        if last_char in ".?!":
            base_cap = caps[0]
        elif last_char in ",;:":
            base_cap = caps[1]
        else:
            base_cap = caps[2]
        
        # Check for emphasis
        if w.get("em"):
            base_cap *= emphasis_boost
        
        # Check for clause boundary (breath point)
        word_clean = re.sub(r"[^a-z]", "", w["word"].lower())
        if breath_at_clauses and word_clean in clause_markers and nat_gap < base_cap * 1.5:
            # Add a small breath pause at clause boundaries
            base_cap = max(base_cap, 0.18)
        
        # Check for section boundary
        if a_end in section_starts or abs(a_end - min(section_starts, default=999)) < 0.5:
            base_cap = max(base_cap, section_pause)
        
        # Check for pre-reveal (word before emphasis or key term)
        if i + 1 < len(words) and words[i + 1].get("em"):
            base_cap = max(base_cap, pre_reveal)
        
        target = base_cap
        
        if nat_gap > target + 0.06:
            cuts.append((a_end + target / 2, b_start - target / 2))
        elif nat_gap < target - 0.02:
            inserts.append((a_end + nat_gap / 2, target - nat_gap))
    
    if not cuts and not inserts:
        return words, float(words[-1]["end"]) if words else 0
    
    # Apply time mapping (same as tighten_voice)
    def map_time(t):
        shift = 0.0
        for a, b in cuts:
            if t >= b:
                shift -= (b - a)
            elif t > a:
                shift -= (t - a)
        for p, d in inserts:
            if t >= p:
                shift += d
        return max(0.0, t + shift)
    
    # Apply to words
    for w in words:
        w["start"] = round(map_time(float(w["start"])), 3)
        w["end"] = round(map_time(float(w["end"])), 3)
    
    new_total = float(words[-1]["end"]) if words else 0
    print(f"⚡ Dynamic pacing: {len(cuts)} cuts, {len(inserts)} inserts, total: {new_total:.1f}s")
    
    return words, new_total


def estimate_wpm(words: list, total_duration: float) -> float:
    """Estimate words per minute from word timings."""
    if not words or total_duration <= 0:
        return 0
    word_count = len(words)
    return word_count / (total_duration / 60)


if __name__ == "__main__":
    # Test with sample
    import sys
    if len(sys.argv) > 1:
        with open(sys.argv[1]) as f:
            spec = json.load(f)
        beats = spec.get("beats", [])
        content_type = detect_content_type(spec, beats)
        profile = get_pace_profile(content_type)
        print(json.dumps({"content_type": content_type, "profile": profile}, indent=2))