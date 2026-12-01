"""Safe adapter for per-beat camera hints consumed by tools.timeline.camera_pass."""
from __future__ import annotations

from typing import Any

ALLOWED_MOVES = {"hold", "push-in", "pull-out", "orbit", "truck", "drift"}


def _bounded_number(value: Any, low: float, high: float):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return max(low, min(high, float(value)))


def validate_camera_hint(raw: Any) -> dict[str, Any]:
    """Keep only camera fields and values supported by camera_pass."""
    if not isinstance(raw, dict):
        return {}
    clean = {}
    move = raw.get("move")
    if isinstance(move, str) and move in ALLOWED_MOVES:
        clean["move"] = move

    amp = _bounded_number(raw.get("amp"), 0.0, 1.0)
    if amp is not None:
        clean["amp"] = round(amp, 3)

    direction = raw.get("dir")
    if direction in (-1, 1) and not isinstance(direction, bool):
        clean["dir"] = int(direction)

    wobble = _bounded_number(raw.get("wobble"), 0.0, 1.0)
    if wobble is not None:
        clean["wobble"] = round(wobble, 3)

    return clean


def apply_camera_hints(spec: dict[str, Any]) -> dict[str, Any]:
    """Sanitize beat cam hints in-place; leave all other beat data untouched.

    Call after direction_parse.apply(spec), before director_pass/camera_pass.
    """
    if not isinstance(spec, dict):
        return spec
    beats = spec.get("beats")
    if not isinstance(beats, list):
        return spec
    for beat in beats:
        if not isinstance(beat, dict) or "cam" not in beat:
            continue
        clean = validate_camera_hint(beat.get("cam"))
        if clean:
            beat["cam"] = clean
        else:
            beat.pop("cam", None)
    return spec
