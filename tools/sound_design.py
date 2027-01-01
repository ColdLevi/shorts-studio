#!/usr/bin/env python3
"""
Stem-Based Sound Design: 4-stem architecture per style.
Stems: FOLEY (per-beat), AMBIENCE (continuous), TONAL (music stems), IMPACT (transitions).
Run after render: python tools/sound_design.py <project_id> [--apply]
Creates a professional 4-stem mix that replaces the flat music track.
"""
import json, os, subprocess, sys, random, shutil
from pathlib import Path

ROOT = Path(__file__).parent.parent
MEDIA = ROOT / "media"
SFX_LIB = MEDIA / "library" / "sfx" / "clips"
MUSIC_LIB = MEDIA / "library" / "music" / "clips"

# Per-style sound palettes (like Lemo cards)
STYLE_SOUNDS = {
    "dev-educator": {
        "foley": ["keys-typing-soft.mp3", "ui-click-soft.mp3", "ui-toggle-on.mp3"],
        "ambience": ["scan-hum.mp3", "stream-soft.mp3"],
        "tonal": "ambient-pad",
        "tonal_stems": {
            "pad": "ambient-pad.mp3",
            "bass": None,  # Would be separate stem file
            "lead": None,
        },
        "impacts": {
            "cut": "keys-typing-soft.mp3",
            "fade": "page-flip.mp3",
            "section": "chime-reward.mp3",
        },
        "music_volume": 0.12,
        "foley_volume": 0.35,
        "ambience_volume": 0.08,
        "impact_volume": 0.5,
    },
    "explainer": {
        "foley": ["ui-click-soft.mp3", "keys-typing-soft.mp3", "pop-reveal.mp3"],
        "ambience": ["scan-hum.mp3", "warm-shimmer.mp3"],
        "tonal": "docu-pluck",
        "tonal_stems": {"pad": "docu-pluck.mp3"},
        "impacts": {"cut": "pop-reveal.mp3", "fade": "whoosh_soft.mp3", "section": "chime-reward.mp3"},
        "music_volume": 0.18,
        "foley_volume": 0.3,
        "ambience_volume": 0.1,
        "impact_volume": 0.45,
    },
    "storytelling": {
        "foley": ["page-flip.mp3", "pencil-scribble.mp3", "warm-shimmer.mp3"],
        "ambience": ["stream-soft.mp3", "owl-hoot.mp3"],
        "tonal": "lullaby-tender",
        "tonal_stems": {"pad": "lullaby-tender.mp3"},
        "impacts": {"cut": "page-flip.mp3", "fade": "whoosh_soft.mp3", "section": "piano-c-maj.mp3"},
        "music_volume": 0.15,
        "foley_volume": 0.25,
        "ambience_volume": 0.12,
        "impact_volume": 0.4,
    },
    "news": {
        "foley": ["ui-click-soft.mp3", "ui-send.mp3", "stamp-hit.mp3"],
        "ambience": ["scan-hum.mp3", "glitch-zap.mp3"],
        "tonal": "tech-pulse",
        "tonal_stems": {"pad": "tech-pulse.mp3"},
        "impacts": {"cut": "stamp-hit.mp3", "fade": "glitch-zap.mp3", "section": "chime-magic.mp3"},
        "music_volume": 0.2,
        "foley_volume": 0.4,
        "ambience_volume": 0.15,
        "impact_volume": 0.55,
    },
    "hype": {
        "foley": ["glitch-zap.mp3", "chime-magic.mp3", "sparkle-soft.mp3", "pop-reveal.mp3"],
        "ambience": ["scan-hum.mp3", "riser-soft.mp3"],
        "tonal": "tech-pulse",
        "tonal_stems": {"pad": "tech-pulse.mp3"},
        "impacts": {"cut": "glitch-zap.mp3", "fade": "sparkle-soft.mp3", "section": "launch-thump.mp3"},
        "music_volume": 0.22,
        "foley_volume": 0.5,
        "ambience_volume": 0.18,
        "impact_volume": 0.6,
    },
    "documentary": {
        "foley": ["knock-solid.mp3", "warm-shimmer.mp3", "pencil-scribble.mp3"],
        "ambience": ["stream-soft.mp3", "scan-hum.mp3"],
        "tonal": "cinematic-min",
        "tonal_stems": {"pad": "cinematic-min.mp3"},
        "impacts": {"cut": "impact-soft.mp3", "fade": "whoosh_soft.mp3", "section": "impact-deep-soft.mp3"},
        "music_volume": 0.16,
        "foley_volume": 0.3,
        "ambience_volume": 0.1,
        "impact_volume": 0.45,
    },
    "default": {
        "foley": ["warm-shimmer.mp3", "keys-typing-soft.mp3"],
        "ambience": ["stream-soft.mp3"],
        "tonal": "docu-pluck",
        "tonal_stems": {"pad": "docu-pluck.mp3"},
        "impacts": {"cut": "impact-soft.mp3", "fade": "page-flip.mp3", "section": "chime-reward.mp3"},
        "music_volume": 0.18,
        "foley_volume": 0.3,
        "ambience_volume": 0.1,
        "impact_volume": 0.45,
    },
}

def get_style(timeline):
    """Extract style recipe from timeline."""
    style = timeline.get("style", {})
    recipe = style.get("recipe", "")
    preset = style.get("preset", "")
    return recipe or preset or "default"

def load_timeline(arg):
    if arg.endswith(".json") and os.path.exists(arg):
        return json.load(open(arg))
    return json.load(open(MEDIA / "projects" / arg / "timeline.json"))

def pick_sfx(foley_list):
    """Pick a random SFX from list that exists."""
    for fname in foley_list:
        path = SFX_LIB / fname
        if path.exists():
            return path
    return None

def build_sound_design(timeline, out_dir, apply=False):
    """Generate 4-stem sound design for the timeline."""
    pid = timeline.get("id", "job")
    style_name = get_style(timeline)
    sounds = STYLE_SOUNDS.get(style_name, STYLE_SOUNDS["default"])
    
    vis = timeline.get("tracks", {}).get("visuals", [])
    voice_clips = timeline.get("tracks", {}).get("voice", [])
    total_dur = timeline.get("duration", 30)
    fps = timeline.get("canvas", {}).get("fps", 30)
    
    # Create stems directory
    stems_dir = out_dir / "stems"
    stems_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"🎵 Building sound design for '{style_name}' style")
    print(f"   Duration: {total_dur:.1f}s, {len(vis)} visual beats")
    
    # 1. FOLEY STEM - per-beat sounds synced to visual actions
    foley_parts = []
    for i, c in enumerate(vis):
        if c.get("kind") in ("image", "ai_video", "stock", "graphic") and c["end"] - c["start"] > 1.0:
            # Add foley at beat start and optionally middle
            for offset in [0.0]:
                t = c["start"] + offset
                if t >= total_dur: continue
                sfx_path = pick_sfx(sounds["foley"])
                if sfx_path:
                    out_name = f"foley_{i:02d}_{int(t*1000)}.mp3"
                    out_path = stems_dir / out_name
                    # Copy and trim to short burst
                    dur = min(0.8, c["end"] - c["start"])
                    subprocess.run([
                        "ffmpeg", "-y", "-v", "error", "-i", str(sfx_path),
                        "-t", f"{dur:.3f}", "-af", f"volume={sounds['foley_volume']}",
                        str(out_path)
                    ], check=False, capture_output=True)
                    if out_path.exists():
                        foley_parts.append((t, out_path))
    
    # 2. AMBIENCE STEM - continuous bed
    amb_path = pick_sfx(sounds["ambience"])
    ambience_file = None
    if amb_path:
        ambience_file = stems_dir / "ambience.mp3"
        subprocess.run([
            "ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-i", str(amb_path),
            "-t", f"{total_dur:.3f}", "-af", f"volume={sounds['ambience_volume']},highpass=f=80,lowpass=f=8000",
            str(ambience_file)
        ], check=False, capture_output=True)
    
    # 3. TONAL MUSIC STEM - stem-based music
    tonal_file = None
    tonal_path = MUSIC_LIB / f"{sounds['tonal']}.mp3"
    if tonal_path.exists():
        tonal_file = stems_dir / "tonal.mp3"
        subprocess.run([
            "ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-i", str(tonal_path),
            "-t", f"{total_dur:.3f}", "-af", f"volume={sounds['music_volume']}",
            str(tonal_file)
        ], check=False, capture_output=True)
    
    # 4. IMPACT STEM - transition punctuation
    impact_parts = []
    for i in range(1, len(vis)):
        b = vis[i]
        trans = b.get("transition", {})
        ttype = trans.get("type", "fade")
        t = b["start"]
        if t >= total_dur: continue
        
        # Map transition type to impact
        if ttype in ("cut", "speed-ramp", "crash-zoom", "glitch-slice"):
            impact_key = "cut"
        elif ttype in ("fade", "dissolve", "blur", "morph"):
            impact_key = "fade"
        else:
            impact_key = "section"
        
        sfx_name = sounds["impacts"].get(impact_key)
        if sfx_name:
            sfx_path = SFX_LIB / sfx_name
            if sfx_path.exists():
                out_name = f"impact_{i:02d}_{int(t*1000)}.mp3"
                out_path = stems_dir / out_name
                subprocess.run([
                    "ffmpeg", "-y", "-v", "error", "-i", str(sfx_path),
                    "-af", f"volume={sounds['impact_volume']}",
                    str(out_path)
                ], check=False, capture_output=True)
                if out_path.exists():
                    impact_parts.append((t, out_path))
    
    print(f"   Foley: {len(foley_parts)} parts")
    print(f"   Ambience: {'✅' if ambience_file else '❌'}")
    print(f"   Tonal: {'✅' if tonal_file else '❌'}")
    print(f"   Impacts: {len(impact_parts)} parts")
    
    if not apply:
        return stems_dir
    
    # Build final mix
    final_mix = out_dir / "final_mix.mp3"
    voice_file = out_dir / "voice.mp3"
    
    if not voice_file.exists():
        print("❌ No voice.mp3 found, cannot mix")
        return stems_dir
    
    # Construct filter complex
    filter_parts = []
    input_files = [str(voice_file)]
    input_idx = 0
    
    # Voice (input 0)
    filter_parts.append("[0:a]volume=1.0,highpass=f=70,lowpass=f=16000,acompressor=threshold=-21dB:ratio=2:attack=15:release=180:makeup=1[voice]")
    
    # Ambience
    if ambience_file and ambience_file.exists():
        input_files.append(str(ambience_file))
        input_idx += 1
        filter_parts.append(f"[{input_idx}:a]volume={sounds['ambience_volume']}[amb]")
    
    # Tonal
    if tonal_file and tonal_file.exists():
        input_files.append(str(tonal_file))
        input_idx += 1
        filter_parts.append(f"[{input_idx}:a]volume={sounds['music_volume']}[tonal]")
    
    # Foley
    for j, (t, foley_file) in enumerate(foley_parts):
        if foley_file.exists():
            input_files.append(str(foley_file))
            input_idx += 1
            filter_parts.append(f"[{input_idx}:a]adelay={int(t*1000)}|{int(t*1000)},volume={sounds['foley_volume']}[foley{j}]")
    
    # Impacts
    for j, (t, impact_file) in enumerate(impact_parts):
        if impact_file.exists():
            input_files.append(str(impact_file))
            input_idx += 1
            filter_parts.append(f"[{input_idx}:a]adelay={int(t*1000)}|{int(t*1000)},volume={sounds['impact_volume']}[impact{j}]")
    
    # Mix all
    all_labels = "[voice]"
    if ambience_file: all_labels += "[amb]"
    if tonal_file: all_labels += "[tonal]"
    for j in range(len(foley_parts)): all_labels += f"[foley{j}]"
    for j in range(len(impact_parts)): all_labels += f"[impact{j}]"
    
    filter_parts.append(f"{all_labels}amix=inputs={1 + (1 if ambience_file else 0) + (1 if tonal_file else 0) + len(foley_parts) + len(impact_parts)}:normalize=0,"
                        f"loudnorm=I=-16:TP=-3:LRA=11:print_format=json[mixed]")
    
    # Write filter complex to file
    filter_script = stems_dir / "mix_filter.txt"
    filter_script.write_text(";\n".join(filter_parts))
    
    # Run FFmpeg mix
    cmd = ["ffmpeg", "-y", "-v", "error"] + sum([["-i", f] for f in input_files], []) + \
          ["-filter_complex_script", str(filter_script), "-map", "[mixed]", 
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(final_mix)]
    
    print(f"   Mixing {len(input_files)} stems...")
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    
    if result.returncode != 0:
        print(f"❌ Mix failed: {result.stderr[:500]}")
        return stems_dir
    
    if final_mix.exists():
        print(f"✅ Final mix: {final_mix} ({final_mix.stat().st_size/1024:.1f} KB)")
        # Also create loudness-normalized version for final video
        final_norm = out_dir / "final_mix_loudnorm.mp3"
        subprocess.run([
            "ffmpeg", "-y", "-v", "error", "-i", str(final_mix),
            "-af", "loudnorm=I=-16:TP=-3:LRA=11:linear=true",
            "-c:a", "aac", "-b:a", "192k", str(final_norm)
        ], check=False, capture_output=True)
        if final_norm.exists():
            print(f"✅ Loudnorm mix: {final_norm}")
    
    return stems_dir

def main():
    if len(sys.argv) < 2:
        print("Usage: python sound_design.py <project_id> [--apply]")
        sys.exit(1)
    
    apply = "--apply" in sys.argv
    pid = sys.argv[1].replace("--apply", "").strip()
    
    t = load_timeline(pid)
    out_dir = MEDIA / "projects" / t.get("id", pid) / "assets"
    
    build_sound_design(t, out_dir, apply=apply)
    print(f"Done. Stems in {out_dir}/stems/")

if __name__ == "__main__":
    main()