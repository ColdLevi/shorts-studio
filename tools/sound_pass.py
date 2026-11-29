#!/usr/bin/env python3
"""Sound pass (step4-sound): place the generated effects on the camera and the layers, then step back.
  whip-*           whoosh_fast just before the cut         push-through   whoosh_soft          carry-*   swish
  hook callout     hit_low                                  callout/corner-text   tick (a number: hit_low)
  illustration / asset / icon   pop
Rules: anchored to the picture clips (so a new voice re-times them), at least 0.45 s apart, the stronger effect wins a clash,
and never more than about one effect per 2.2 s. Settle (the quick camera punch) stays silent on purpose.
Regenerated each run: only the ones this pass made (ids gs1, gs2, ...) are replaced. Never fails the build."""
import json, os, re, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import timeline as TL

SFX_DIR = "library/sfx/gen/"
PRIO = {"whoosh_fast": 5, "hit_low": 4, "whoosh_soft": 3, "swish": 3, "pop": 2, "tick": 1, "riser": 4}
VOL = {"whoosh_fast": 0.42, "whoosh_soft": 0.34, "swish": 0.55, "hit_low": 0.38, "pop": 0.3, "tick": 0.28, "riser": 0.3}
_NUM = re.compile(r"\d")

CL = "library/sfx/clips/"
VARIANTS = {
    "whoosh_fast": [(CL + "whoosh-soft.mp3", 0.85)],
    "whoosh_soft": [(CL + "whoosh-soft.mp3", 0.85), (CL + "whoosh-wind.mp3", 0.85)],
    "swish": [(CL + "whoosh-wind.mp3", 0.6)],
    "hit_low": [(CL + "impact-soft.mp3", 0.85), (CL + "impact-deep-soft.mp3", 0.7)],
    "tick": [(CL + "ui-click-soft.mp3", 0.9)],
    "pop": [(CL + "pop-reveal.mp3", 0.85)],
    "riser": [(CL + "riser-soft.mp3", 0.85)],
}


def _user_opts(root, name):
    """The owner's own uploaded sounds for this role (catalog.json, source user-upload*). Preferred when present."""
    if os.environ.get("SFX_USER_PREFER", "on").lower() == "off":
        return []
    try:
        cat = json.load(open(os.path.join(root, "media", "library", "sfx", "catalog.json"), encoding="utf-8"))
        out = []
        for c in cat.get("clips") or []:
            if c.get("role") == name and str(c.get("source", "")).startswith("user-upload"):
                rel = "library/sfx/" + str(c.get("file", ""))
                if os.path.exists(os.path.join(root, "media", rel)):
                    out.append((rel, 0.85))
        return out
    except Exception:
        return []


def _pk(name, n, seed):
    key = (name, n)
    if key in _pk.memo:
        return _pk.memo[key]
    k = _pk.cnt.get(name, 0)
    _pk.cnt[name] = k + 1
    root = getattr(TL, "ROOT", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    opts = [(SFX_DIR + name + ".wav", 1.0)] + [o for o in VARIANTS.get(name, []) if os.path.exists(os.path.join(root, "media", o[0]))]
    opts = _user_opts(root, name) or opts
    _po = _pack_opts(root, _ACTIVE.get("id"), name)
    if _po:
        opts = _po
    try:   # step-cards-sound-files
        import lemo_style as LS
        _co = LS.sound_opts(root, _ACTIVE.get("id"), name)
        if _co:
            opts = _co
    except Exception as _e:
        print("style card sounds skipped:", _e)
    _pk.memo[key] = opts[(seed + k) % len(opts)]
    return _pk.memo[key]


_pk.memo, _pk.cnt = {}, {}


_ACTIVE = {}


def _pack_opts(root, pid, name):
    """None = pack not configured (keep old behaviour); [] = pack-only and this role has no pack sound (silent); list = pack sounds."""
    if not pid:
        return None
    try:
        import shutil
        pk = json.load(open(os.path.join(root, "styles", pid, "pack.json"), encoding="utf-8"))
        sn = pk.get("sounds") or {}
        roles = sn.get("roles") or {}
        if not roles or sn.get("mode", "pack-only") != "pack-only":
            return None
        f = roles.get(name)
        if not f:
            return []
        out = []
        for fn in (f if isinstance(f, list) else [f]):
            src = os.path.join(root, "styles", pid, "sounds", str(fn))
            if os.path.isfile(src):
                rel = "library/sfx/pack/%s/%s" % (pid, fn)
                dst = os.path.join(root, "media", rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copyfile(src, dst)
                out.append((rel, 1.0))
        return out
    except Exception:
        return None


def _pack_gate(t, ev):
    _ACTIVE["id"] = str((t.get("style") or {}).get("learned") or "")
    root = getattr(TL, "ROOT", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return [e for e in ev if _pack_opts(root, _ACTIVE["id"], e[1]) != []]


def _treat_silences(t, vis, keep):  # step-treatment-sil
    try:
        import os as _os
        if _os.getenv("STUDIO_TREATMENT_SIL", "off").strip().lower() not in ("on", "1", "true"):
            return keep
        tr = (t.get("meta") or {}).get("treatment") or {}
        sil = tr.get("silences") or []
        if not sil or len(tr.get("shots") or []) != len(vis):
            return keep
        out, done = list(keep), []
        for s in sil:
            n = int(s.get("before_beat"))
            if n < 2 or n > len(vis):
                continue
            v = vis[n - 1]
            T = float(v["start"])
            out = [e for e in out if not (T - 1.2 <= e[0] < T + 0.5)]
            out.append((T, "hit_low", v["id"], 0.0))
            done.append(round(T, 2))
        if _os.getenv("STUDIO_MUSIC_DIP", "off").strip().lower() in ("on", "1", "true"):   # step-music-dip
            for m in (t.get("tracks") or {}).get("music") or []:
                m["dips"] = [[round(max(0.0, x - 1.2), 2), round(x + 0.05, 2)] for x in done]
        out.sort(key=lambda e: e[0])
        if done:
            print("treatment silences at:", done)
        return out
    except Exception as e:
        print("treatment silences skipped:", e)
        return keep


def sound_pass(t):
    tr = t.setdefault("tracks", {})
    vis = tr.get("visuals") or []
    if not vis:
        return t
    spec_off = str((t.get("meta") or {}).get("sound", "")).lower() in ("off", "none")
    if spec_off:
        return t
    byid = {v["id"]: v for v in vis}
    ev = []     # (time, name, anchor, offset)
    for i, c in enumerate(vis):
        trn = c.get("transition") or {}
        ty, du = trn.get("type"), float(trn.get("duration") or 0)
        if i == 0 or not ty or not du:
            continue
        try:   # step-cards-sound-trans
            import lemo_style as LS
            _role = LS.transition_role(t, ty)
        except Exception:
            _role = None
        if _role:
            ev.append((c["start"] - du * 0.5, _role, c["id"], -du * 0.5))
            continue
        if ty.startswith("whip"):
            ev.append((c["start"] - du * 0.75, "whoosh_fast", c["id"], -du * 0.75))
        elif ty == "push-through":
            ev.append((c["start"] - du * 0.6, "whoosh_soft", c["id"], -du * 0.6))
        elif ty.startswith("carry"):
            ev.append((c["start"] - du * 0.5, "swish", c["id"], -du * 0.5))
    for l in tr.get("layers") or []:
        a = byid.get(l.get("anchor"))
        k = l.get("kind")
        if not a:
            continue
        at, off = l["start"], round(float(l.get("delay") or 0.15), 3)
        if k in ("kinetic", "settle-title", "corner-text", "depth-text", "chapter-card"):
            hard = bool(_NUM.search(l.get("text") or "")) or k in ("depth-text", "chapter-card")
            ev.append((at, "hit_low" if hard else "tick", a["id"], off))
        elif k in ("illustration", "asset", "icon-pop", "chart", "panel"):
            ev.append((at + 0.12, "pop", a["id"], round(off + 0.12, 3)))
    ev = _pack_gate(t, ev)
    ev.sort(key=lambda e: (e[0], -PRIO[e[1]]))
    keep = []
    for e in ev:
        if keep and e[0] - keep[-1][0] < 1.0:
            if PRIO[e[1]] > PRIO[keep[-1][1]]:
                keep[-1] = e
            continue
        keep.append(e)
    dur = float(t.get("duration") or vis[-1]["end"])
    cap = max(2, int(dur / 6))
    try:   # step-cards-sound-cap
        import lemo_style as LS
        cap = LS.sound_cap(t, dur, cap)
    except Exception:
        pass
    if len(keep) > cap:
        keep = sorted(sorted(keep, key=lambda e: -PRIO[e[1]])[:cap], key=lambda e: e[0])
    keep = _treat_silences(t, vis, keep)  # step-treatment-sil
    _pk.memo.clear(); _pk.cnt.clear()
    _seed = zlib.crc32(str((vis[0].get("narration") or vis[0].get("id") or "") + str(len(vis))).encode())
    old = [s for s in tr.get("sfx") or [] if not str(s.get("id", "")).startswith("gs")]
    new = [{"id": "gs%d" % (n + 1), "src": _pk(e[1], n, _seed)[0], "at": round(max(0.0, e[0]), 3), "volume": round(VOL[e[1]] * _pk(e[1], n, _seed)[1], 3), "anchor": e[2], "offset": round(e[3], 3)}
           for n, e in enumerate(keep)]
    tr["sfx"] = old + new
    t.setdefault("meta", {})["sound"] = "%d effects: %s" % (len(new), ", ".join(sorted({e[1] for e in keep})))
    return t


def main():
    pid = sys.argv[1]
    tp = os.path.join(TL.project_dir(pid), "timeline.json")
    t = json.load(open(tp))
    sound_pass(t)
    json.dump(t, open(tp, "w"), indent=1, ensure_ascii=False)
    print("sound_pass:", (t.get("meta") or {}).get("sound"))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("sound_pass: skipped (", e, ")")
