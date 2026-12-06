"""Style cards (styles/lemo-*.json): a fixed look plus the rules the director follows. Marker: step-cards.
Off unless STUDIO_CARDS=on. A video uses a card when the request names it ("lemo watercolor") or when the
STUDIO_STYLE variable names it. Nothing here prints on import."""
import glob, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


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
    for k in ("caption_style", "caption_font", "style_tokens", "title_style"):
        spec.pop(k, None)
    redrawn = 0
    for b in spec.get("beats") or []:
        # code-drawn cards, stock footage and AI video would break the look: every beat becomes a picture
        if b.pop("graphic", None) is not None or b.pop("scene", None) is not None:
            redrawn += 1
        if str(b.get("tool") or "").lower() in ("stock", "higgsfield", "huggingface", "pixellab"):
            b["tool"] = "flux"
        b.pop("still", None)
        if not str(b.get("image_prompt") or "").strip():
            b["image_prompt"] = "A clear scene that shows this: " + str(b.get("narration") or spec.get("topic") or "")[:240]
    print("style card: %s (%d graphic card(s) turned into pictures)" % (c["id"], redrawn))
    return c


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
