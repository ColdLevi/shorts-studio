#!/usr/bin/env python3
"""install_board.py: directed graphics for scenes (cards, book, lanes, triangle, funding, bars, leg, check, close).
Run from ~/shorts-studio on branch deskpip (or a branch cut from it). All-or-nothing; backs up SceneBeat.tsx as .pre-board.
Also writes arb-spec-board.json (the arbitrage spec with a board on each scene) into ~/storage/downloads."""
import glob, json, os, shutil, sys

W = "remotion/src/packs/whatif/"
dl = os.path.expanduser("~/storage/downloads/")
srcs = sorted(glob.glob(dl + "Board*.tsx"), key=os.path.getmtime)
if not srcs: sys.exit("Board.tsx not found in ~/storage/downloads")
board = open(srcs[-1]).read()
sb = open(W + "SceneBeat.tsx").read()
problems = []
if "BOARDS" in sb: problems.append("SceneBeat.tsx already patched")
def once(old, new):
    global sb
    if sb.count(old) != 1: problems.append("anchor found %s times: %s" % (sb.count(old), old[:50]))
    else: sb = sb.replace(old, new)
once("import { ROOMS, Room, RoomKind } from './rooms';", "import { ROOMS, Room, RoomKind } from './rooms';\nimport { BOARDS } from './Board';")
once("  talk?: string;", "  board?: string;                // directed graphic big, Pip in a small window: cards book lanes triangle funding bars leg check close\n  talk?: string;")
DIRECTED = '\n// Directed scene: the scripted graphic fills the frame, Pip (the same Stage) sits in a small window and keeps talking.\nconst Directed: React.FC<{ s: SceneSpec }> = ({ s }) => {\n  const frame = useCurrentFrame();\n  const { fps, durationInFrames, width, height, vw, vh, portrait } = useView();\n  const Board = BOARDS[s.board || \'\'];\n  const k = portrait ? 0.5 : 0.45;\n  const cx = portrait ? 0 : -450, cy = portrait ? -450 : 0;\n  const fade = s.board === \'close\' ? interpolate(frame, [durationInFrames - Math.round(fps * 0.9), durationInFrames], [0, 1], CLAMP) : 0;\n  const left = portrait ? (width - width * k) / 2 : width - width * k - 40;\n  const bottom = portrait ? 0 : 40;\n  const { board: _b, ...rest } = s;\n  return (\n    <AbsoluteFill style={{ background: \'#150c26\', overflow: \'hidden\' }}>\n      <svg width={width} height={height} viewBox={`${-vw / 2} ${-vh / 2} ${vw} ${vh}`} style={{ position: \'absolute\', inset: 0 }}>\n        <defs><radialGradient id="bd-bg" cx="0.5" cy="0.4" r="0.8"><stop offset="0" stopColor="#2a1850" /><stop offset="1" stopColor="#120a22" /></radialGradient></defs>\n        <rect x={-vw / 2} y={-vh / 2} width={vw} height={vh} fill="url(#bd-bg)" />\n        <g transform={`translate(${cx} ${cy})`}>{Board ? <Board frame={frame} fps={fps} dur={durationInFrames} /> : null}</g>\n      </svg>\n      <div style={{ position: \'absolute\', left, bottom, width: width * k, height: height * k, borderRadius: 28, overflow: \'hidden\', border: \'5px solid #f6efe6\', boxShadow: \'0 10px 40px rgba(0,0,0,0.5)\' }}>\n        <div style={{ width, height, transform: `scale(${k})`, transformOrigin: \'top left\', position: \'relative\' }}>\n          <Stage s={rest as SceneSpec} />\n        </div>\n      </div>\n      {fade > 0 ? <AbsoluteFill style={{ background: \'#000\', opacity: fade }} /> : null}\n    </AbsoluteFill>\n  );\n};\n'
once("\nexport const SceneBeat:", DIRECTED + "\nexport const SceneBeat:")
once("    default: return <Stage s={spec} />;", "    default: return spec.board ? <Directed s={spec} /> : <Stage s={spec} />;")
if problems:
    print("NOTHING CHANGED:"); [print(" -", p) for p in problems]; sys.exit(1)
shutil.copy(W + "SceneBeat.tsx", W + "SceneBeat.tsx.pre-board")
open(W + "SceneBeat.tsx", "w").write(sb)
open(W + "Board.tsx", "w").write(board)
print("patched SceneBeat.tsx, wrote Board.tsx")

specs = sorted(glob.glob(dl + "arb-spec*.json"), key=os.path.getmtime)
specs = [s for s in specs if "board" not in s]
if specs:
    d = json.load(open(specs[-1]))
    kinds = ["cards", "book", "lanes", "triangle", "funding", "bars", "leg", "check", "close"]
    for b, k in zip(d["beats"], kinds):
        b["scene"]["board"] = k
    out = dl + "arb-spec-board.json"
    json.dump(d, open(out, "w"), separators=(",", ":"))
    print("wrote", out, len(d["beats"]), "scenes")
else:
    print("no arb-spec*.json found; spec not written")
