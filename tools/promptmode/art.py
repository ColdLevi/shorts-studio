"""Art layer for recipe mode: icon lookup (Iconify) and strict SVG sanitising.

Everything that reaches the page is data that passed an allow-list: no scripts, no external
references, no styles. Icons are fetched by trusted code, never by model-written code.
"""
import hashlib
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

ICON_PREFIXES = "lucide,tabler,iconoir,ph,mdi,material-symbols"   # MIT / ISC / Apache-2.0 sets
PREF_ORDER = ["lucide", "tabler", "iconoir", "ph", "mdi", "material-symbols"]
VARIANTS = ("-bold", "-fill", "-duotone", "-thin", "-light", "-off", "-slash")
SVG_NS = "{http://www.w3.org/2000/svg}"
TAGS = {"svg", "g", "path", "circle", "ellipse", "rect", "line", "polyline", "polygon", "defs",
        "linearGradient", "radialGradient", "stop", "clipPath"}
ATTRS = {"viewBox", "fill", "stroke", "stroke-width", "stroke-linecap", "stroke-linejoin",
         "stroke-opacity", "fill-opacity", "opacity", "d", "cx", "cy", "r", "rx", "ry", "x", "y",
         "width", "height", "x1", "y1", "x2", "y2", "points", "transform", "id", "offset",
         "stop-color", "stop-opacity", "gradientUnits", "gradientTransform", "clip-path",
         "fill-rule", "clip-rule", "stroke-dasharray", "stroke-miterlimit"}
SAFE_VALUE = re.compile(r"^[#A-Za-z0-9 .,()\-+%@_:]*$")
MAX_CHARS, MAX_ELEMS, MAX_D = 14000, 90, 5000


def sanitize_svg(text):
    """Returns (clean_svg_string or None, error or None)."""
    if not isinstance(text, str) or not text.strip():
        return None, "empty svg"
    text = text.strip()
    if len(text) > MAX_CHARS:
        return None, f"svg too large ({len(text)} chars, max {MAX_CHARS}); simplify the drawing"
    if "<!" in text or "<?" in text:
        text = re.sub(r"<\?.*?\?>|<!--.*?-->|<!DOCTYPE[^>]*>", "", text, flags=re.S).strip()
    if "xmlns=" not in text.split(">", 1)[0]:
        text = text.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"', 1)
    text = re.sub(r'\sxmlns:xlink="[^"]*"', "", text)
    try:
        root = ET.fromstring(text)
    except ET.ParseError as e:
        return None, f"svg is not well-formed XML ({e})"
    if root.tag != SVG_NS + "svg":
        return None, "root element must be <svg>"
    count = [0]

    def clean(el):
        tag = el.tag.replace(SVG_NS, "") if isinstance(el.tag, str) else ""
        if tag not in TAGS:
            raise ValueError(f"element <{tag or '?'}> is not allowed")
        count[0] += 1
        if count[0] > MAX_ELEMS:
            raise ValueError(f"too many elements (max {MAX_ELEMS})")
        for k in list(el.attrib):
            name = k.replace(SVG_NS, "")
            v = el.attrib.pop(k)
            if name not in ATTRS:
                continue                      # unknown attributes (style, on*, href, class...) are dropped
            if name == "d":
                if len(v) > MAX_D or not re.fullmatch(r"[MmLlHhVvCcSsQqTtAaZz0-9eE .,\-+\s]*", v):
                    raise ValueError("path data not allowed")
            elif name in ("clip-path", "fill", "stroke") and "url(" in v:
                if not re.fullmatch(r"url\(#[A-Za-z0-9_-]+\)", v.strip()):
                    raise ValueError("only url(#id) references are allowed")
            elif not SAFE_VALUE.match(v) or "javascript" in v.lower():
                raise ValueError(f"value not allowed in {name}")
            if name == "id" and not re.fullmatch(r"[A-Za-z0-9_-]{1,30}", v):
                raise ValueError("bad id")
            el.set(name, v)
        if el.text and el.text.strip():
            el.text = None
        for ch in list(el):
            clean(ch)
        el.tail = None

    try:
        clean(root)
    except ValueError as e:
        return None, str(e)
    if not root.get("viewBox"):
        w, h = root.get("width", "24"), root.get("height", "24")
        try:
            root.set("viewBox", f"0 0 {float(re.sub('[^0-9.]', '', w) or 24):g} {float(re.sub('[^0-9.]', '', h) or 24):g}")
        except ValueError:
            return None, "svg needs a viewBox such as viewBox=\"0 0 200 200\""
    for a in ("width", "height"):
        root.attrib.pop(a, None)
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    out = ET.tostring(root, encoding="unicode")
    out = out.replace("ns0:", "").replace(":ns0", "")
    return out, None


def _http_get(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": "shorts-studio-prompt-mode"})
    return urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8", "replace")


def _score(icon_id, query, prefixes=PREF_ORDER):
    prefix, _, name = icon_id.partition(":")
    pi = prefixes.index(prefix) if prefix in prefixes else 9
    q = query.lower().replace(" ", "-")
    if name == q:
        m = 0
    elif name.startswith(q + "-") or name.startswith(q):
        m = 2
    elif q in name:
        m = 4
    else:
        m = 6
    v = 5 if any(name.endswith(s) for s in VARIANTS) else 0
    return pi * 10 + m + v


_cache = {}


def resolve_icon(query, fetch=_http_get, retries=3):
    """Returns (svg or None, icon_id or None, status) with status in ok | none | network."""
    query = re.sub(r"[^a-z0-9 -]", "", str(query).lower()).strip()[:30]
    if not query:
        return None, None, "none"
    if query in _cache:
        return _cache[query]
    result, last = (None, None, "none"), None
    for attempt in range(retries):
        try:
            url = ("https://api.iconify.design/search?query=" + urllib.parse.quote(query)
                   + "&limit=48&prefixes=" + ICON_PREFIXES)
            icons = json.loads(fetch(url)).get("icons", [])
            if not icons:
                result = (None, None, "none")
                break
            for icon_id in sorted(icons, key=lambda i: _score(i, query))[:3]:
                prefix, _, name = icon_id.partition(":")
                raw = fetch(f"https://api.iconify.design/{prefix}/{name}.svg")
                svg, err = sanitize_svg(raw)
                if svg:
                    result = (svg, icon_id, "ok")
                    break
            break
        except Exception as e:  # noqa: BLE001  (network trouble: retry)
            last = e
            time.sleep(2 * (attempt + 1))
            result = (None, None, "network")
    if result[2] != "network":
        _cache[query] = result
    return result


def prepare_art(story, fetch=_http_get):
    """Resolve icons / sanitise drawn svgs for every scene. Returns (problems the model can fix, notes)."""
    problems, notes = [], []
    for i, s in enumerate(story["scenes"]):
        art = s.pop("art", None)
        if not art:
            continue
        if art.get("svg"):
            svg, err = sanitize_svg(art["svg"])
            if err:
                problems.append(f"scene {i + 1}: your drawn svg was rejected: {err}")
            else:
                s["artSvg"], s["artSrc"] = svg, "drawn"
            continue
        got = None
        for q in art.get("icon", []):
            svg, icon_id, status = resolve_icon(q, fetch)
            if status == "ok":
                got = (svg, icon_id, q)
                break
            if status == "network":
                notes.append(f"scene {i + 1}: icon lookup for '{q}' failed (network); scene drawn without art")
                got = False
                break
        if got:
            s["artSvg"], s["artSrc"], s["artIcon"], s["artQuery"] = got[0], "icon", got[1], got[2]
        elif got is None:
            problems.append(f"scene {i + 1}: no icon found for {art.get('icon')}. Use a simpler, common English "
                            "noun (one or two queries), or draw your own with \"svg\".")
    return problems, notes


def svg_hash(svg):
    return hashlib.sha1(svg.encode()).hexdigest()[:12]
