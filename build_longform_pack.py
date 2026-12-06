#!/usr/bin/env python3
"""build_longform_pack.py - write the long-form style pack as plain JSON files.

Usage:
    python3 build_longform_pack.py [PACK_DIR] [--force]

Default PACK_DIR: ~/shorts-studio/styles/longform-1
Standard library only. Does NOT touch styles/index.json, the bot, git or the
network. Existing files are skipped unless --force is given.

Everything marked "measured" comes from the four style reports (GFS, FN, 3AM,
NCM). Colour hex values, sizes and timings are PROPOSALS: the reports only name
colours, they never measured exact values.
"""
import json
import os
import sys

SHARED_RULES = [
    "One idea per screen: short title or big number, lots of empty space.",
    "Flat vector cards with thin borders, icons, token or dot grids, tables. No stock footage.",
    "Believable fake apps with a visible cursor. Invented brand data, real-product look.",
    "Build-up reveal: empty box, labels, values, then a red or green outcome. Dim the old diagram behind the new one.",
    "Colour logic: green fine or output, red failure or wrong, one main accent, one highlight, grey baseline.",
    "Very low cut rate (0 to 1.3 per minute). Change happens inside the screen.",
    "Even loudness (LRA 2.0 to 3.3 LU), speech-dominant mids, little treble.",
    "Running joke or cast is optional (story layer). Punchline or outro at the end.",
    "Big on-screen numbers and short bold cards for key beats.",
]

THEMES = {
    "dark-mono": {
        "status": "proposal",
        "based_on": ["GFS", "FN", "3AM"],
        "colors": {
            "bg": "#0b0d0c",
            "card": "#121513",
            "card_border": "#2f3431",
            "text": "#e6ebe8",
            "text_dim": "#8a918d",
            "ok": "#3ddc84",
            "bad": "#ff5a52",
            "system": "#4d9bff",
            "secondary": "#a78bfa",
            "highlight": "#f2c14e",
        },
        "fonts": {"title": "monospace", "body": "monospace", "numbers": "monospace"},
        "title_style": {"case": "upper", "weight": "medium", "position": "top-left"},
        "highlight_style": "green underline or box on the key phrase",
        "optional": {"handwritten_notes": "green italic with small arrows (FN only)"},
    },
    "light-explainer": {
        "status": "proposal",
        "based_on": ["NCM"],
        "colors": {
            "bg": "#f7f2e7",
            "card": "#ffffff",
            "card_border": "#e4ddc9",
            "text": "#26215c",
            "text_dim": "#5f5e5a",
            "ok": "#3b6d11",
            "bad": "#a32d2d",
            "system": "#185fa5",
            "secondary": "#534ab7",
            "highlight": "#ba7517",
        },
        "fonts": {"title": "bold sans", "body": "sans", "numbers": "bold sans"},
        "title_style": {
            "case": "sentence",
            "weight": "bold",
            "position": "top-left",
            "accent_word": "one word per title in the secondary colour",
        },
        "corner_logo": {"position": "top-right", "on_every_slide": True},
    },
}

COMPONENTS = {
    "canvas": {"aspect": "16:9", "width": 1920, "height": 1080, "fps": 30},
    "list": [
        "title_card", "big_number", "card", "token_pill", "code_chip",
        "app_window_with_cursor", "trace_or_table", "mark_tick", "mark_cross",
        "mark_question",
    ],
    "cursor": {"always_visible": True, "move_ms": 450},
    "reveal": {
        "order": ["empty_box", "labels", "values", "outcome"],
        "step_ms": 350,
        "dim_previous_diagram": True,
    },
    "cuts": {"max_per_minute": 1.3, "prefer": "motion inside the screen"},
}

STORY_LAYER = {
    "enabled_by_default": False,
    "items": ["character_cutout_on_dark_bg", "clock_stamps", "running_counter", "outro_gag"],
    "do_not_copy": ["third-party game footage", "real brand logos"],
}

AUDIO_TARGETS = {
    "status": "ranges pending the owner's listening notes",
    "loudness_lufs": {"default": [-16, -14], "quiet_voice_only": -20, "hot_music_bed": -8},
    "peak_db_max": -1.0,
    "loudness_range_lu": [2.0, 3.3],
    "measured": {
        "GFS": {"lufs": -13.3, "lra": 2.2, "peak_db": -0.4, "silences": 22},
        "FN": {"lufs": -8.2, "lra": 2.0, "peak_db": 0.0, "silences": 2},
        "3AM": {"lufs": -15.5, "lra": 3.3, "peak_db": 1.7, "silences": 15},
        "NCM": {"lufs": -20.0, "lra": 2.4, "peak_db": -1.6, "silences": 141},
    },
    "note": "Silence counts and band energies are only roughly comparable across reports.",
}

PACK = {
    "name": "longform-1",
    "kind": "long-form explainer, landscape",
    "status": "proposal, not applied to the bot",
    "themes": list(THEMES),
    "default_theme": "dark-mono",
    "story_layer": "off",
    "sources": ["style-report-gfs", "style-report-friday-night",
                "style-report-3am", "style-report-ncm", "style-comparison"],
    "shared_rules": SHARED_RULES,
}


def write(dirpath, name, data, force):
    path = os.path.join(dirpath, name)
    if os.path.exists(path) and not force:
        print("skip (exists):", path)
        return
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print("wrote:", path)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    force = "--force" in sys.argv
    pack_dir = os.path.expanduser(args[0] if args else "~/shorts-studio/styles/longform-1")
    os.makedirs(pack_dir, exist_ok=True)
    write(pack_dir, "pack.json", PACK, force)
    for name, theme in THEMES.items():
        write(pack_dir, name + ".json", theme, force)
    write(pack_dir, "components.json", COMPONENTS, force)
    write(pack_dir, "story-layer.json", STORY_LAYER, force)
    write(pack_dir, "audio-targets.json", AUDIO_TARGETS, force)
    print("done. styles/index.json was NOT changed.")


if __name__ == "__main__":
    main()
