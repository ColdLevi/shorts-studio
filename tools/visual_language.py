"""REAS-inspired visual-language analysis for Shorts Studio.

Provider-agnostic by design: pass a callback backed by the project's existing
Gemini helper or LLM proxy. This module never reads secrets or makes requests.
"""
from __future__ import annotations

import json
import re
from typing import Any, Callable

HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")

VISUAL_LANGUAGE_PROMPT = r"""
Analyze the supplied visual-reference notes as a production design system.
Describe techniques, not the identity of a creator, channel, brand, character,
or copyrighted property. Do not reproduce logos, names, signature characters,
or exact compositions. Extract reusable visual principles that can be
implemented independently.

Return ONLY one JSON object with this schema:
{
  "name": "short neutral style name",
  "summary": "one concise paragraph",
  "palette": {
    "primary": "#RRGGBB",
    "secondary": "#RRGGBB",
    "accent": "#RRGGBB",
    "background": "#RRGGBB",
    "text": "#RRGGBB"
  },
  "typography": {
    "character": "e.g. condensed editorial sans",
    "weight": "e.g. bold",
    "case": "uppercase|sentence case|mixed",
    "placement": "short placement description"
  },
  "composition": {
    "framing": "shot and subject framing",
    "negative_space": "where and how it is used",
    "safe_margins": "where text and graphics should stay clear",
    "depth": "layering and depth treatment"
  },
  "shapes_and_graphics": ["short concrete visual rules"],
  "lighting_and_grade": "lighting, contrast, colour treatment",
  "motion": {
    "personality": "e.g. restrained, mechanical, fluid, kinetic",
    "easing": "descriptive easing guidance",
    "tempo": "descriptive pacing guidance",
    "transitions": ["descriptive transition principles"]
  },
  "texture": ["grain, paper, scanlines, glow, or none as appropriate"],
  "signature_details": ["small repeatable design details"],
  "avoid": ["elements to avoid when implementing this language"],
  "source_notes": "what could and could not be inferred from the supplied notes",
  "confidence": 0.0
}

Use concise, actionable descriptions. Do not invent measurements, exact font names,
or technical values that are not supported by the reference notes. If a detail is
unclear, say so. confidence must be between 0 and 1.
"""


def _clean_text(value: Any, limit: int = 500) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join(value.split())[:limit]


def _clean_list(value: Any, limit: int = 12, item_limit: int = 180) -> list[str]:
    if not isinstance(value, list):
        return []
    out = []
    for item in value[:limit]:
        text = _clean_text(item, item_limit)
        if text:
            out.append(text)
    return out


def _clean_palette(value: Any) -> dict[str, str]:
    value = value if isinstance(value, dict) else {}
    result = {}
    for key in ("primary", "secondary", "accent", "background", "text"):
        colour = value.get(key)
        if isinstance(colour, str) and HEX_RE.fullmatch(colour.strip()):
            result[key] = colour.strip().upper()
    return result


def normalize_visual_direction(raw: Any) -> dict[str, Any]:
    """Return a bounded, JSON-safe visual direction report."""
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except (TypeError, ValueError):
            raw = {}
    if not isinstance(raw, dict):
        raw = {}

    typography = raw.get("typography") if isinstance(raw.get("typography"), dict) else {}
    composition = raw.get("composition") if isinstance(raw.get("composition"), dict) else {}
    motion = raw.get("motion") if isinstance(raw.get("motion"), dict) else {}

    try:
        confidence = float(raw.get("confidence", 0.0))
    except (TypeError, ValueError):
        confidence = 0.0
    confidence = max(0.0, min(1.0, confidence))

    return {
        "name": _clean_text(raw.get("name"), 60) or "Visual reference study",
        "summary": _clean_text(raw.get("summary"), 700),
        "palette": _clean_palette(raw.get("palette")),
        "typography": {
            "character": _clean_text(typography.get("character"), 120),
            "weight": _clean_text(typography.get("weight"), 60),
            "case": _clean_text(typography.get("case"), 40),
            "placement": _clean_text(typography.get("placement"), 180),
        },
        "composition": {
            "framing": _clean_text(composition.get("framing"), 180),
            "negative_space": _clean_text(composition.get("negative_space"), 180),
            "safe_margins": _clean_text(composition.get("safe_margins"), 180),
            "depth": _clean_text(composition.get("depth"), 180),
        },
        "shapes_and_graphics": _clean_list(raw.get("shapes_and_graphics")),
        "lighting_and_grade": _clean_text(raw.get("lighting_and_grade"), 240),
        "motion": {
            "personality": _clean_text(motion.get("personality"), 120),
            "easing": _clean_text(motion.get("easing"), 180),
            "tempo": _clean_text(motion.get("tempo"), 180),
            "transitions": _clean_list(motion.get("transitions"), limit=8),
        },
        "texture": _clean_list(raw.get("texture"), limit=8),
        "signature_details": _clean_list(raw.get("signature_details"), limit=8),
        "avoid": _clean_list(raw.get("avoid"), limit=8),
        "source_notes": _clean_text(raw.get("source_notes"), 300),
        "confidence": confidence,
    }


def visual_direction_to_style_tokens(
    direction: dict[str, Any], base_tokens: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Translate learned visual traits only into supported renderer tokens."""
    tokens = dict(base_tokens) if isinstance(base_tokens, dict) else {}
    if not isinstance(direction, dict):
        return tokens

    def has(text: str, *terms: str) -> bool:
        text = text.lower()
        return any(re.search(r"\b" + re.escape(term) + r"\b", text) for term in terms)

    palette = direction.get("palette") or {}
    if isinstance(palette, dict):
        accent = palette.get("accent")
        if isinstance(accent, str) and HEX_RE.fullmatch(accent):
            tokens["accent"] = accent.upper()

        colours = []
        for key in ("background", "primary", "secondary"):
            value = palette.get(key)
            if isinstance(value, str) and HEX_RE.fullmatch(value):
                value = value.upper()
                if value not in colours:
                    colours.append(value)
        if colours:
            tokens["palette"] = colours

    typography = direction.get("typography") or {}
    if isinstance(typography, dict):
        character = _clean_text(typography.get("character"), 120).lower()
        font = None
        if has(character, "condensed", "narrow"):
            font = "Oswald"
        elif has(character, "serif", "editorial"):
            font = "Playfair Display"
        elif has(character, "geometric"):
            font = "Space Grotesk"
        elif has(character, "monospaced", "mono"):
            font = "Roboto"
        elif has(character, "sans", "humanist"):
            font = "Inter"

        if font:
            tokens["font"] = font
            caption = dict(tokens.get("caption") or {})
            caption.setdefault("font", font)
            tokens["caption"] = caption

        weight = _clean_text(typography.get("weight"), 60).lower()
        case = _clean_text(typography.get("case"), 40).lower()
        placement = _clean_text(typography.get("placement"), 180).lower()

        caption = dict(tokens.get("caption") or {})
        if has(weight, "black", "extra bold", "heavy"):
            caption["weight"] = 900
        elif has(weight, "bold", "semibold"):
            caption["weight"] = 800
        elif has(weight, "regular", "medium", "light"):
            caption["weight"] = 500

        if has(case, "uppercase", "upper case", "all caps"):
            caption["case"] = "upper"
        elif has(case, "sentence case"):
            caption["case"] = "none"
        elif has(case, "lowercase", "lower case"):
            caption["case"] = "lower"

        if has(placement, "top", "upper"):
            caption["position"] = "top"
        elif has(placement, "middle", "center", "centre"):
            caption["position"] = "middle"
        elif has(placement, "bottom", "lower"):
            caption["position"] = "bottom"

        if caption:
            tokens["caption"] = caption

    motion = direction.get("motion") or {}
    if isinstance(motion, dict):
        personality = _clean_text(motion.get("personality"), 120).lower()
        if has(personality, "restrained", "mechanical", "minimal", "static"):
            tokens["motion"] = "static"
        elif has(personality, "fluid", "smooth", "floating", "drifting"):
            tokens["motion"] = "drift"
        elif has(personality, "handheld", "documentary handheld"):
            tokens["motion"] = "handheld"
        elif has(personality, "parallax", "layered depth"):
            tokens["motion"] = "parallax"
        elif has(personality, "kinetic", "energetic", "dynamic"):
            tokens["motion"] = "kenburns"

        transition_text = " ".join(_clean_list(motion.get("transitions"), limit=8)).lower()
        transition_map = (
            ("page-turn", ("page turn", "page-turn")),
            ("slide-up", ("slide up", "slide-up")),
            ("slide-left", ("slide left", "slide-left")),
            ("slide-right", ("slide right", "slide-right")),
            ("dissolve", ("dissolve",)),
            ("fade", ("fade",)),
            ("wipe", ("wipe",)),
            ("cut", ("hard cut", "hard-cut", "cut")),
            ("zoom-in", ("zoom in", "zoom-in",)),
            ("zoom-out", ("zoom out", "zoom-out")),
            ("flash", ("flash",)),
            ("blur", ("blur",)),
        )
        selected = []
        for value, aliases in transition_map:
            if has(transition_text, *aliases) and value not in selected:
                selected.append(value)
        if selected:
            tokens["transitions"] = selected[:6]

    visual_text = " ".join(
        _clean_list(direction.get("texture"), limit=8)
        + _clean_list(direction.get("shapes_and_graphics"), limit=12)
        + [_clean_text(direction.get("composition", {}).get("depth"), 180)]
    ).lower()

    for backdrop, terms in (
        ("blueprint", ("blueprint", "technical drawing")),
        ("grid", ("grid", "graph paper")),
        ("paper", ("paper", "printed page")),
        ("dots", ("dot pattern", "halftone dots")),
    ):
        if has(visual_text, *terms):
            tokens["backdrop"] = backdrop
            break

    fx_texture = None
    for texture in ("paper", "film", "vhs", "grain"):
        if has(visual_text, texture):
            fx_texture = texture
            break
    if fx_texture:
        fx = dict(tokens.get("fx") or {})
        fx["texture"] = fx_texture
        tokens["fx"] = fx

    return tokens

def analyze_reference(
    reference_notes: str,
    generate_json: Callable[[str], Any],
    base_tokens: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Analyze reference notes using an injected existing model callback."""
    notes = _clean_text(reference_notes, 6000)
    if not notes:
        raise ValueError("reference_notes must contain a description or observations")
    if not callable(generate_json):
        raise TypeError("generate_json must be a callable using an existing model connection")

    raw = generate_json(VISUAL_LANGUAGE_PROMPT + "\n\nREFERENCE NOTES:\n" + notes)
    direction = normalize_visual_direction(raw)
    tokens = visual_direction_to_style_tokens(direction, base_tokens)
    return {
        "name": direction["name"],
        "summary": direction["summary"],
        "visual_direction": direction,
        "style_tokens": tokens,
        "source_notes": direction["source_notes"],
    }
