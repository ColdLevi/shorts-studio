#!/usr/bin/env python3
"""install_deskpip.py: Pip sits and types at a desk, talks in sync with the voice, a monitor fills with text, a calculator gets real key presses.
Run from ~/shorts-studio. All-or-nothing; backs up as *.pre-deskpip. Needs desk.tsx and desk-math.ts next to this file."""
import json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
D = "remotion/src/packs/whatif/"
for f in ("desk.tsx", "desk-math.ts"):
    if not os.path.exists(os.path.join(HERE, f)):
        print("missing", f, "next to the installer"); sys.exit(1)
files = {k: open(D + k, encoding="utf-8").read() for k in ("rig.ts", "SceneBeat.tsx", "catalog.json")}
new = dict(files); problems = []
if "desk-math" in files["SceneBeat.tsx"]: problems.append("already installed")

def once(n, old, rep):
    c = new[n].count(old)
    if c != 1: problems.append("%s: anchor found %d times: %s" % (n, c, old[:70]))
    else: new[n] = new[n].replace(old, rep)

# rig.ts
once("rig.ts", "  eyes: Eyes; mouth: Mouth; walk?: boolean;\n};", "  eyes: Eyes; mouth: Mouth; walk?: boolean; typing?: boolean;\n};")
once("rig.ts", "};\n\nconst lerp = (",
 "  sit:     { la: [22, 90],    ra: [28, 96],    ll: [88, 3], rl: [82, -3], lean: 6,  tilt: 2,  lift: 55,  sh: 0,  eyes: 'open',  mouth: 'smile' },\n"
 "  type:    { la: [22, 90],    ra: [28, 96],    ll: [88, 3], rl: [82, -3], lean: 9,  tilt: 6,  lift: 55,  sh: 0,  eyes: 'open',  mouth: 'smile', typing: true },\n"
 "};\n\nconst lerp = (")
once("rig.ts", "eyes: pick.eyes, mouth: pick.mouth, walk: pick.walk,", "eyes: pick.eyes, mouth: pick.mouth, walk: pick.walk, typing: pick.typing,")
once("rig.ts", "  const hip: P2 = [0, HIP_Y + p.lift + bob];",
 "  if (p.typing) {\n    const k1 = Math.sin(t * 13), k2 = Math.sin(t * 11 + 1.9);\n    la = [la[0], la[1] + 9 * k1]; ra = [ra[0] + 4 * k2, ra[1] + 9 * k2];\n    bob += Math.sin(t * 3.1) * 1.2;\n  }\n  const hip: P2 = [0, HIP_Y + p.lift + bob];")
# SceneBeat.tsx
s = "SceneBeat.tsx"
once(s, "import { Prop } from './props';", "import { Prop } from './props';\nimport { Workstation } from './desk';\nimport type { ScreenSpec } from './desk';\nimport { mouthFor } from './desk-math';")
once(s, "shot?: 'wide' | 'medium' | 'close' | 'insert';", "shot?: 'wide' | 'medium' | 'close' | 'insert' | 'desk';")
once(s, "  seed?: number;\n};", "  seed?: number;\n  desk?: boolean;                // Pip sits at a desk (chair, keyboard, monitor)\n  screen?: ScreenSpec;           // desk: monitor text { title, lines[], tone[] } (tone ok | bad per line)\n  calc?: string;                 // desk: calculator key presses, e.g. \"64340-64100=\"\n  talk?: string;                 // mouth levels, one digit per 1/12 s (0 silent .. 9 loud), made from the voice file\n};")
once(s, "const A = POSES[s.pose || 'stand'] || POSES.stand;", "const A = POSES[s.pose || (s.desk ? 'type' : 'stand')] || POSES.stand;")
once(s, "  const J = rigAt(pose, t);", "  const J = rigAt(pose, t);\n  const mouth = mouthFor(s.talk, t, pose.mouth);")
once(s, "const x0 = s.x ?? -90;", "const x0 = s.x ?? (s.desk ? 100 : -90);")
once(s, "    insert: { f: hand, k: 3.4 },", "    insert: { f: hand, k: 3.4 },\n    desk: { f: [250, -270], k: 1.25 },")
once(s, "mouth={pose.mouth}", "mouth={mouth}")
once(s, '        <ellipse cx={px} cy="8" rx="120" ry="16" fill="#000" opacity="0.38" />',
 '        {s.desk ? <Workstation frame={frame} fps={fps} dur={durationInFrames} px={px} screen={s.screen} calc={s.calc} /> : null}\n        <ellipse cx={px} cy="8" rx="120" ry="16" fill="#000" opacity="0.38" />')
# catalog.json
try:
    cat = json.loads(files["catalog.json"]); o = cat["options"]
    if "sit" not in o["pose"]: o["pose"] += ["sit", "type"]
    if "desk" not in o["shot"]: o["shot"] += ["desk"]
    o["desk"] = "true: Pip sits at a desk with a chair, keyboard and monitor; default pose is type (hands typing). Use shot desk to see the whole desk."
    o["screen"] = "desk only: monitor content {title, lines[up to 7 short lines], tone[] 'ok' or 'bad' per line}; lines appear one by one"
    o["calc"] = "desk only: a calculator appears instead of the monitor and keys are pressed, e.g. \"64340-64100=\" (digits . + - * / =)"
    o["talk"] = "mouth levels from the voice file (one digit per 1/12 s); set by the build, never write it by hand"
    new["catalog.json"] = json.dumps(cat, indent=2, ensure_ascii=False) + "\n"
except Exception as e:
    problems.append("catalog.json: %s" % e)
if problems:
    print("NOTHING CHANGED. Problems:"); [print(" -", p) for p in problems]; sys.exit(1)
for k, v in new.items():
    if v != files[k]:
        shutil.copy(D + k, D + k + ".pre-deskpip"); open(D + k, "w", encoding="utf-8").write(v); print("patched", k)
for f in ("desk.tsx", "desk-math.ts"):
    shutil.copy(os.path.join(HERE, f), D + f); print("added", f)
print("done")
