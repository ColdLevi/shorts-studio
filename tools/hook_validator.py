#!/usr/bin/env python3
"""Hook Validator: analyzes the first 3 seconds of a script for retention potential.
Usage: python tools/hook_validator.py <project_id|timeline.json>
Scores the hook on: visual change density, audio energy, caption presence, promise clarity.
"""
import json, os, re, sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
MEDIA = ROOT / "media"

def load_timeline(arg):
    if arg.endswith(".json") and os.path.exists(arg):
        return json.load(open(arg))
    return json.load(open(MEDIA / "projects" / arg / "timeline.json"))

def analyze_hook(timeline):
    """Analyze first 3 seconds for hook quality."""
    vis = timeline.get("tracks", {}).get("visuals", [])
    words = timeline.get("tracks", {}).get("captions", {}).get("words", [])
    voice_clips = timeline.get("tracks", {}).get("voice", [])
    
    hook_vis = [c for c in vis if c["start"] < 3.0]
    hook_words = [w for w in words if w["start"] < 3.0]
    hook_audio = [a for a in voice_clips if a.get("start", 0) < 3.0]
    
    score = 0
    max_score = 100
    details = []
    
    # 1. Visual change density (0-25 pts)
    # Count transitions/cuts in first 3s
    cuts = len([c for c in hook_vis if c["start"] > 0.1])
    if cuts >= 2:
        score += 25
        details.append("✅ Visual density: 2+ shots in first 3s")
    elif cuts == 1:
        score += 15
        details.append("⚠️ Visual density: 1 shot in first 3s (add a cut)")
    else:
        details.append("❌ Visual density: Single static shot in first 3s")
    
    # 2. Audio energy / voice presence (0-20 pts)
    if hook_audio:
        first_word = min(w["start"] for w in hook_words) if hook_words else 99
        if first_word < 0.5:
            score += 20
            details.append("✅ Voice starts immediately (<0.5s)")
        elif first_word < 1.0:
            score += 15
            details.append("⚠️ Voice starts at {first_word:.1f}s (aim for <0.5s)")
        else:
            score += 5
            details.append(f"❌ Voice delayed to {first_word:.1f}s")
    else:
        details.append("❌ No voice in first 3s")
    
    # 3. Caption presence (0-15 pts)
    if hook_words:
        score += 15
        details.append("✅ Captions present in hook")
    else:
        details.append("❌ No captions in first 3s")
    
    # 4. Hook text quality (0-25 pts)
    hook_narration = " ".join(w["word"] for w in hook_words)
    hook_text = hook_narration.lower()
    
    # Promise words
    promise_words = ["how", "why", "what", "secret", "mistake", "truth", "shocking", "never", "always", "best", "worst", "free", "easy", "fast"]
    promise_count = sum(1 for w in promise_words if w in hook_text)
    if promise_count >= 2:
        score += 15
        details.append(f"✅ Promise language: {promise_count} trigger words")
    elif promise_count == 1:
        score += 8
        details.append(f"⚠️ One promise word ({promise_count})")
    else:
        details.append("❌ No promise/hook words detected")
    
    # Question or bold statement
    if "?" in hook_narration or any(w in hook_text for w in ["stop", "don't", "never", "always", "must"]):
        score += 10
        details.append("✅ Question or command structure")
    else:
        details.append("⚠️ Consider a question or bold command")
    
    # 5. Visual-audio sync (0-15 pts)
    # Check if first visual change aligns with first word
    if hook_vis and hook_words:
        first_vis = min(c["start"] for c in hook_vis if c["start"] > 0)
        first_word = min(w["start"] for w in hook_words)
        sync_diff = abs(first_vis - first_word)
        if sync_diff < 0.3:
            score += 15
            details.append(f"✅ Visual-audio sync: {sync_diff:.2f}s")
        elif sync_diff < 0.6:
            score += 8
            details.append(f"⚠️ Visual-audio offset: {sync_diff:.2f}s")
        else:
            details.append(f"❌ Visual-audio misaligned: {sync_diff:.2f}s")
    
    return score, max_score, details, hook_narration[:100]

def main():
    if len(sys.argv) < 2:
        print("Usage: python hook_validator.py <project_id|timeline.json>")
        sys.exit(1)
    
    t = load_timeline(sys.argv[1])
    score, max_score, details, hook_preview = analyze_hook(t)
    
    pct = score / max_score * 100
    grade = "🟢 STRONG" if pct >= 75 else "🟡 NEEDS WORK" if pct >= 50 else "🔴 WEAK"
    
    print(f"\n{'='*50}")
    print(f"HOOK ANALYSIS: {score}/{max_score} ({pct:.0f}%) - {grade}")
    print(f"{'='*50}")
    print(f"Preview: \"{hook_preview}...\"")
    print()
    for d in details:
        print(f"  {d}")
    print()
    
    if pct < 75:
        print("💡 SUGGESTIONS:")
        if "Visual density" in str(details):
            print("  - Add a cut at 1s and 2s in the hook")
        if "Voice" in str(details):
            print("  - Move first word to <0.5s (tighten_voice does this)")
        if "Promise" in str(details):
            print("  - Add a hook word: how/why/secret/mistake/truth/best")
        if "Captions" in str(details):
            print("  - Ensure captions enabled for first 3s")
        if "sync" in str(details):
            print("  - Align first visual change with first word")
    
    sys.exit(0 if pct >= 50 else 1)

if __name__ == "__main__":
    main()