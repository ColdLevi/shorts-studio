#!/usr/bin/env python3
"""Editorial look for the HyperFrames builder (tools/hf_build.py).
Used when captions == "editorial" or style.look == "editorial": paper-coloured caption bar, Inter captions, Fraunces headlines.
Also draws the hook ("depth-text": a big word between the picture and the cut-out subject), a feature Remotion has and this builder lacked."""
import html, re

TOKENS = {"paper": "#F5F5F0", "ink": "#1B2430", "slate": "#5C6675", "rule": "#D8DAD3",
          "blue": "#2744C7", "gain": "#1E7A55", "loss": "#B23A32"}

# captions: a quiet paper bar, sentence case, no outline, no glow (rides on the existing .subtitle class)
CSS = (".cap .editorial{font-family:'Inter',sans-serif;font-weight:600;line-height:1.3;text-transform:none;"
       "background:rgba(245,245,240,.94);color:#1B2430;padding:.3em .55em;border-radius:.18em;"
       "-webkit-text-stroke:0;text-shadow:none}")


def is_editorial(captions, style):
    return captions == "editorial" or (style or {}).get("look") == "editorial"


def depth(ly, c, A, wrap, pos, W, H, u, editorial, font, clip_end):
    """Hook text behind the subject. Returns (html, ops) or None.
    html goes inside the scene wrapper after the picture: text first, cut-out on top, so the subject covers the word.
    ops are ("set", sel, vars, at) or ("fromTo", sel, from, to, at)."""
    text = str(ly.get("text") or "").strip()
    cut_src = ly.get("cutout") or c.get("cutout")
    rel = A.add(cut_src) if cut_src else None
    if not (text and rel):
        return None
    fam = re.sub(r"[^A-Za-z0-9 ]", "", str(font or "Inter")) or "Inter"
    size = min(200 * u, 0.9 * W / (max(1, len(text)) * 0.58))
    top = int(float(ly.get("y", 0.3)) * H - size / 2)
    color = TOKENS["paper"] if editorial else "#ffffff"
    style = ("position:absolute;left:0;right:0;top:%dpx;text-align:center;font-family:'%s',serif;font-weight:800;"
             "font-size:%dpx;line-height:1;letter-spacing:-.02em;color:%s;white-space:nowrap") % (top, fam, size, color)
    sel = "#%sdt" % wrap
    s0 = float(ly.get("start") or c.get("start") or 0)
    e0 = min(float(ly.get("end") or clip_end), clip_end)
    push = float(ly.get("push") or 0)
    dur = max(0.2, e0 - s0)
    ops = [("set", sel, {"opacity": 0, "transformOrigin": "50% 50%"}, 0),
           ("fromTo", sel, {"opacity": 0}, {"opacity": 1, "duration": 0.3, "ease": "power2.out"}, s0)]
    if push:
        ops.append(("fromTo", sel, {"scale": 1}, {"scale": 1 + push, "duration": dur, "ease": "power1.inOut"}, s0))
    ops.append(("fromTo", sel, {"opacity": 1}, {"opacity": 0, "duration": 0.25, "ease": "power2.in"}, max(s0 + 0.3, e0 - 0.25)))
    out = ('<div id="%sdt" style="%s">%s</div><img id="%scut" class="fill" src="%s" alt=""%s>'
           % (wrap, style, html.escape(text), wrap, rel, pos))
    return out, ops
