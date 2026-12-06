#!/usr/bin/env python3
"""install_charrise.py - add a per-character text animation to the Studio text overlay.

Run from the shorts-studio repo root:  python3 install_charrise.py
A text overlay with  "anim": "char-rise"  now types itself in one character at a time: each
letter rises into place with a small bounce, the optional `sub` line (smaller, under it)
rises in after it, the whole thing fades out slowly, and `gradient: "black"` puts a soft
black fade behind the text.

New optional fields on a text overlay (all have defaults):
  anim     "char-rise"
  size     font size in px on a 1080 short side (default 120)
  stagger  seconds between letters (default 0.045)
  bounce   0 to 1, how far a letter overshoots (default 0.45 = a subtle bounce, about 5 px at size 120)
  fadeOut  seconds of slow fade at the end (default 1.2)
  gradient "black" | "none"
  subColor colour of the `sub` line

Edits (all or nothing; backups name.pre-charrise):
  remotion/src/studio/types.ts, remotion/src/studio/Overlays.tsx, timeline/timeline.schema.json
Nothing is committed or pushed.
"""
import json, os, re, shutil, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
TYPES = os.path.join(ROOT, "remotion/src/studio/types.ts")
OVER = os.path.join(ROOT, "remotion/src/studio/Overlays.tsx")
SCHEMA = os.path.join(ROOT, "timeline/timeline.schema.json")

COMPONENT = r"""// charrise: anim 'char-rise' - one character at a time rises into place with a small bounce, slow fade-out, optional black scrim
const charBackOut = (p: number, k: number) => { const s = 1.70158 * k; const x = p - 1; return 1 + (s + 1) * x * x * x + s * x * x; };
const CharRise: React.FC<{ o: TextOverlay; L: Layout; f: any; frame: number; fps: number; len: number; top: number }> = ({ o, L, f, frame, fps, len, top }) => {
  const u = L.u;
  const stagger = Math.max(0.01, Math.min(0.2, o.stagger ?? 0.045));
  const bounce = Math.max(0, Math.min(1, o.bounce ?? 0.45));
  const fadeOut = Math.max(0.2, Math.min(4, o.fadeOut ?? 1.2));
  const size = (o.size ?? 120) * u;
  const text = String(o.text || '');
  const words = text.split(' ');
  const settle = 0.5;
  const out = interpolate(frame, [Math.max(0, len - fadeOut) * fps, len * fps], [1, 0], CLAMP);
  const subAt = Math.max(0, Math.min(len - fadeOut - 0.3, Array.from(text).length * stagger + 0.1));
  const subP = interpolate(frame, [subAt * fps, (subAt + 0.6) * fps], [0, 1], CLAMP);
  const scrimIn = interpolate(frame, [0, 0.4 * fps], [0, 1], CLAMP);
  let idx = 0;
  return (
    <AbsoluteFill>
      {o.gradient === 'black' ? (
        <div style={{ position: 'absolute', left: 0, right: 0, top: top - 240 * u, height: size * 2.6 + 480 * u, opacity: scrimIn * out,
          background: 'linear-gradient(to bottom, rgba(0,0,0,0), rgba(0,0,0,0.7) 38%, rgba(0,0,0,0.7) 62%, rgba(0,0,0,0))' }} />
      ) : null}
      <AbsoluteFill style={{ alignItems: 'center', top, opacity: out }}>
        <div style={{ textAlign: 'center', maxWidth: L.w - L.pad * 2 }}>
          <div style={{ color: o.color || 'white', fontFamily: f.family, fontWeight: f.weight(900), fontSize: size, lineHeight: 1.05, textShadow: '0 4px 18px rgba(0,0,0,0.6)' }}>
            {words.map((w, wi) => (
              <span key={wi} style={{ display: 'inline-block', whiteSpace: 'nowrap', marginRight: wi < words.length - 1 ? 0.28 * size : 0 }}>
                {Array.from(w).map((ch, ci) => {
                  const k = idx++;
                  const p = Math.min(1, Math.max(0, (frame - k * stagger * fps) / (settle * fps)));
                  const e = charBackOut(p, bounce * 2);
                  return <span key={ci} style={{ display: 'inline-block', opacity: Math.min(1, p * 3), transform: `translateY(${(1 - e) * 0.55 * size}px)` }}>{ch}</span>;
                })}
              </span>
            ))}
          </div>
          {o.sub ? (
            <div style={{ marginTop: 10 * u, color: o.subColor || o.color || 'white', fontFamily: f.family, fontWeight: f.weight(600), fontSize: size * 0.36, letterSpacing: 2 * u,
              opacity: subP, transform: `translateY(${(1 - subP) * 0.2 * size}px)`, textShadow: '0 3px 12px rgba(0,0,0,0.7)' }}>{o.sub}</div>
          ) : null}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

"""

BRANCH = """  if (o.kind === 'text' && o.anim === 'char-rise') {
    return <CharRise o={o} L={L} f={f} frame={frame} fps={fps} len={len} top={top} />;
  }
"""

TYPE_FIELDS = """  anim?: 'char-rise';
  size?: number;
  stagger?: number;
  bounce?: number;
  fadeOut?: number;
  gradient?: 'black' | 'none';
  subColor?: string;
"""

SCHEMA_PROPS = {
    "anim": {"enum": ["char-rise"]},
    "size": {"type": "number"}, "stagger": {"type": "number"}, "bounce": {"type": "number"},
    "fadeOut": {"type": "number"}, "gradient": {"enum": ["black", "none"]}, "subColor": {"type": "string"},
}


def die(msg):
    print("SKIPPED, nothing changed: " + msg)
    sys.exit(1)


def read(p):
    if not os.path.exists(p):
        die("file not found: " + os.path.relpath(p, ROOT))
    return open(p, encoding="utf-8").read()


def main():
    types, over = read(TYPES), read(OVER)
    if "char-rise" in types or "CharRise" in over:
        print("already installed")
        return

    m = re.search(r"(  font\?: string;\n  color\?: string;\n  background\?: string;\n)(\};\n\s*export type TimelineLayerKeyframe)", types)
    if not m or len(re.findall(r"  font\?: string;\n  color\?: string;\n  background\?: string;\n\};", types)) != 1:
        die("TextOverlay type block not found exactly once in types.ts")
    new_types = types[:m.end(1)] + TYPE_FIELDS + types[m.start(2):]

    if len(re.findall(r"^const OverlayBase: React\.FC<", over, flags=re.M)) != 1:
        die("OverlayBase not found exactly once in Overlays.tsx")
    if len(re.findall(r"^  if \(o\.kind === 'text'\) \{\n", over, flags=re.M)) != 1:
        die("the text branch not found exactly once in Overlays.tsx")
    old_wrap = "  if (o.kind === 'image' || o.kind === 'chapter') return <OverlayBase {...props} />;"
    if over.count(old_wrap) != 1:
        die("the Overlay wrapper line not found exactly once in Overlays.tsx")
    new_over = re.sub(r"^const OverlayBase: React\.FC<", lambda _m: COMPONENT + "const OverlayBase: React.FC<", over, count=1, flags=re.M)
    new_over = re.sub(r"^  if \(o\.kind === 'text'\) \{\n", lambda _m: BRANCH + "  if (o.kind === 'text') {\n", new_over, count=1, flags=re.M)
    new_over = new_over.replace(old_wrap, "  if (o.kind === 'image' || o.kind === 'chapter' || (o.kind === 'text' && o.anim)) return <OverlayBase {...props} />;")

    new_schema = None
    if os.path.exists(SCHEMA):
        raw = open(SCHEMA, encoding="utf-8").read()
        try:
            sj = json.loads(raw)
            props = sj["properties"]["tracks"]["properties"]["overlays"]["items"]["properties"]
            for k, v in SCHEMA_PROPS.items():
                props.setdefault(k, v)
            ind = re.search(r"\n( +)\"", raw)
            new_schema = json.dumps(sj, indent=len(ind.group(1)) if ind else 2, ensure_ascii=False) + ("\n" if raw.endswith("\n") else "")
        except Exception as e:
            print("note: schema not updated (%s); the renderer does not need it" % e)

    for p, new in ((TYPES, new_types), (OVER, new_over), (SCHEMA, new_schema)):
        if new is None:
            continue
        if not os.path.exists(p + ".pre-charrise"):
            shutil.copy(p, p + ".pre-charrise")
        open(p, "w", encoding="utf-8").write(new)
        print("OK", os.path.relpath(p, ROOT), "(backup .pre-charrise)")


main()
