#!/usr/bin/env python3
"""install_fxall.py: camera keyframes (cam.keys), background blur control (cam.blur), bend (gfx.bend).
Run from ~/shorts-studio. All-or-nothing: checks every anchor first, backs up as *.pre-fxall, then writes."""
import os, sys, shutil

R = "remotion/src/studio/"
files = {k: open(R + k).read() for k in ("camera-math.ts", "Camera.tsx", "GpuFX.tsx")}
new = dict(files)
problems = []

def once(name, old, rep):
    if new[name].count(old) != 1:
        problems.append("%s: anchor found %d times: %s" % (name, new[name].count(old), old[:60]))
    else:
        new[name] = new[name].replace(old, rep)

# ---- camera-math.ts ----
n = "camera-math.ts"
if "CamKey" in new[n]:
    problems.append("camera-math.ts already patched")
once(n, "export type Cam = { move: CamMove; amp?: number; dir?: 1 | -1; wobble?: number };",
 "export type CamKey = { t: number; x?: number; y?: number; zoom?: number; rot?: number; tilt?: number; ease?: 'linear' | 'in-out' | 'out' };\n"
 "// keys: t is 0..1 across the clip; x,y are fractions of the frame (ceiling still applies); blur = far-layer blur in px (cutout scenes).\n"
 "export type Cam = { move: CamMove; amp?: number; dir?: 1 | -1; wobble?: number; keys?: CamKey[]; blur?: number };")
KEYS = """  if (c.keys && c.keys.length >= 2) {
    const ks = [...c.keys].filter((k) => k && typeof k.t === 'number').sort((m, n2) => m.t - n2.t);
    if (ks.length >= 2) {
      let i = 0;
      while (i < ks.length - 2 && q > ks[i + 1].t) i++;
      const A = ks[i], B = ks[i + 1];
      const r = clamp((q - A.t) / Math.max(1e-6, B.t - A.t), 0, 1);
      const f = B.ease === 'linear' ? r : B.ease === 'out' ? OUT(r) : IN_OUT(r);
      const mix = (a: number | undefined, b: number | undefined, d: number) => (a ?? d) + ((b ?? d) - (a ?? d)) * f;
      x = mix(A.x, B.x, 0); y = mix(A.y, B.y, 0); zoom = mix(A.zoom, B.zoom, 1); rot = mix(A.rot, B.rot, 0); tilt = mix(A.tilt, B.tilt, 0);
    }
  }
"""
s = new[n]
i0 = s.find("export function pose(")
i1 = s.find("  const w = wobbleAmt(c);", i0)
if i0 < 0 or i1 < 0:
    problems.append("camera-math.ts: pose() anchor missing")
else:
    new[n] = s[:i1] + KEYS + s[i1:]

# ---- Camera.tsx ----
once("Camera.tsx", "(3 * u).toFixed(2)", "((cam.blur ?? 3) * u).toFixed(2)")

# ---- GpuFX.tsx ----
g = "GpuFX.tsx"
once(g, "import { barrelDistortion } from '@remotion/effects/barrel-distortion';",
 "import { barrelDistortion } from '@remotion/effects/barrel-distortion';\nimport { wave } from '@remotion/effects/wave';")
once(g, "  focus_pull?: boolean;\n};", "  focus_pull?: boolean;\n  bend?: number;   // 0..1 gentle ripple (wave effect), animated\n};")
once(g, "vibrance: num(g.vibrance, -1, 1), focus_pull: !!g.focus_pull,", "vibrance: num(g.vibrance, -1, 1), focus_pull: !!g.focus_pull, bend: num(g.bend, 0, 1),")
once(g, "!!g.vibrance ||", "!!g.vibrance || !!g.bend ||")
once(g, "  if (g.barrel) fx.push(barrelDistortion({ amount: g.barrel }));",
 "  if (g.barrel) fx.push(barrelDistortion({ amount: g.barrel }));\n"
 "  // bend: amplitude and wavelength units are a first guess, tune after a test render\n"
 "  if (g.bend) fx.push(wave({ amplitude: g.bend * 14 * L.u, wavelength: 340 * L.u, phase: (frame / fps) * 1.4, direction: 'vertical' }));")

if problems:
    print("NOTHING CHANGED. Problems:"); [print(" -", p) for p in problems]; sys.exit(1)
for k, v in new.items():
    if v != files[k]:
        shutil.copy(R + k, R + k + ".pre-fxall")
        open(R + k, "w").write(v)
        print("patched", k)
print("done")
