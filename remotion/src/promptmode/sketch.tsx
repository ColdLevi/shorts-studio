import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { loadFont as loadArchivo } from "@remotion/google-fonts/ArchivoBlack";
import { loadFont as loadHand } from "@remotion/google-fonts/PatrickHand";
import { loadFont as loadMono } from "@remotion/google-fonts/JetBrainsMono";
import { loadFont as loadCaveat } from "@remotion/google-fonts/Caveat";

// Dark-sketch explainer kit: black canvas, hand-drawn diagrams that grow as the narrator names them.
// Everything is laid out in a 1280x720 design space and scaled to the composition (use 16:9).
// Times (`at`, `dur`) are in seconds from the start of the current Sequence. Motion comes only from the frame.
const FONT = {
  title: loadArchivo("normal", { weights: ["400"], subsets: ["latin"] }).fontFamily,
  hand: loadHand("normal", { weights: ["400"], subsets: ["latin"] }).fontFamily,
  mono: loadMono("normal", { weights: ["400", "700"], subsets: ["latin"] }).fontFamily,
  cav: loadCaveat("normal", { weights: ["400", "700"], subsets: ["latin"] }).fontFamily,
};
export const SK = { bg: "#050505", ink: "#f2f2f2", dim: "#9c9c9c", green: "#23e04e", red: "#ff3b30",
  yellow: "#fbbc05", teal: "#2dd4bf", blue: "#4285f4", gray: "#8a8a8a", panel: "#0d0d0d" };

const clamp = (x: number) => Math.min(1, Math.max(0, x));
const easeOutBack = (p: number) => { const c1 = 1.70158, c3 = c1 + 1; p = clamp(p); return 1 + c3 * Math.pow(p - 1, 3) + c1 * Math.pow(p - 1, 2); };
const easeIO = (p: number) => { p = clamp(p); return p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2; };
const useSec = () => { const f = useCurrentFrame(); const { fps } = useVideoConfig(); return f / fps; };

// "*word*" = accent colour, "[[word]]" = white highlight box
const rich = (s: string, accent: string) =>
  s.split(/(\*[^*]+\*|\[\[[^\]]+\]\])/).filter(Boolean).map((p, i) =>
    p.startsWith("*") ? <span key={i} style={{ color: accent }}>{p.slice(1, -1)}</span>
    : p.startsWith("[[") ? <span key={i} style={{ background: SK.ink, color: "#000", padding: "0 14px" }}>{p.slice(2, -2)}</span>
    : <React.Fragment key={i}>{p}</React.Fragment>);

const Logo: React.FC = () => (
  <svg width={52} height={46} viewBox="0 0 52 46" style={{ position: "absolute", left: 30, bottom: 26 }}>
    {[[26,3],[4,18],[48,18],[14,43],[38,43]].map((a, i, all) => all.slice(i + 1).map((b, j) =>
      <line key={i + "_" + j} x1={a[0]} y1={a[1]} x2={b[0]} y2={b[1]} stroke={SK.green} strokeWidth={1} opacity={0.8} />))}
    {[[26,3],[4,18],[48,18],[14,43],[38,43]].map((a, i) => <circle key={i} cx={a[0]} cy={a[1]} r={2.6} fill={SK.green} />)}
  </svg>
);

// Wrapper: black canvas + design space. Put every other piece inside it.
export const Sketch: React.FC<{ children?: React.ReactNode; logo?: boolean }> = ({ children, logo = true }) => {
  const { width } = useVideoConfig();
  const k = width / 1280;
  return (
    <AbsoluteFill style={{ background: SK.bg }}>
      <div style={{ position: "absolute", left: 0, top: 0, width: 1280, height: 720, transform: `scale(${k})`, transformOrigin: "0 0", overflow: "hidden" }}>
        <svg width={0} height={0} style={{ position: "absolute" }}>
          <defs>
            <filter id="sk-wobble" filterUnits="userSpaceOnUse" x={0} y={0} width={1280} height={720}>
              <feTurbulence type="fractalNoise" baseFrequency="0.013" numOctaves={2} seed={3} result="n" />
              <feDisplacementMap in="SourceGraphic" in2="n" scale={3} />
            </filter>
          </defs>
        </svg>
        {children}
        {logo ? <Logo /> : null}
      </div>
    </AbsoluteFill>
  );
};

// Camera pan/zoom over the design space. from/to = { x, y, s }: the point at the centre and the zoom.
export const SkCam: React.FC<{ from?: { x: number; y: number; s: number }; to: { x: number; y: number; s: number }; at?: number; dur?: number; children?: React.ReactNode }> =
  ({ from = { x: 640, y: 360, s: 1 }, to, at = 0, dur = 1.2, children }) => {
    const t = useSec();
    const p = easeIO((t - at) / dur);
    const x = from.x + (to.x - from.x) * p, y = from.y + (to.y - from.y) * p, s = from.s + (to.s - from.s) * p;
    return <div style={{ position: "absolute", left: 0, top: 0, width: 1280, height: 720, transform: `translate(640px,360px) scale(${s}) translate(${-x}px,${-y}px)`, transformOrigin: "0 0" }}>{children}</div>;
  };

// Big title with an optional sub line and green kicker. Use "*red*" and "[[box]]" in the text.
export const SkTitle: React.FC<{ text: string; sub?: string; kicker?: string; at?: number; x?: number; y?: number; size?: number; w?: number; accent?: string }> =
  ({ text, sub, kicker, at = 0, x = 84, y = 56, size = 56, w = 1100, accent = SK.red }) => {
    const t = useSec();
    const o = clamp((t - at) / 0.3), dy = (1 - easeIO((t - at) / 0.4)) * 14;
    const so = clamp((t - at - 0.35) / 0.3), ko = clamp((t - at - 0.8) / 0.4);
    return (
      <div style={{ position: "absolute", left: x, top: y, width: w }}>
        <div style={{ fontFamily: FONT.title, fontSize: size, lineHeight: 1.08, letterSpacing: -0.5, color: SK.ink, opacity: o, transform: `translateY(${dy}px)` }}>{rich(text, accent)}</div>
        {sub ? <div style={{ fontFamily: FONT.hand, fontSize: 28, color: SK.dim, marginTop: 14, opacity: so }}>{sub}</div> : null}
        {kicker ? <div style={{ fontFamily: FONT.cav, fontSize: 32, color: SK.green, marginTop: 16, opacity: ko, transform: "rotate(-1.5deg)", transformOrigin: "0 50%" }}>{kicker}</div> : null}
      </div>
    );
  };

// A handwritten note.  size 22-30; rot -3..3
export const SkNote: React.FC<{ x: number; y: number; text: string; at?: number; color?: string; size?: number; rot?: number; w?: number; font?: "hand" | "cav"; align?: "left" | "center" }> =
  ({ x, y, text, at = 0, color = SK.ink, size = 26, rot = 0, w = 420, font = "hand", align = "left" }) => {
    const t = useSec();
    const o = clamp((t - at) / 0.3);
    const lines = text.split("\n");
    return (
      <div style={{ position: "absolute", left: x, top: y, width: w, opacity: o, transform: `rotate(${rot}deg) translateY(${(1 - o) * 8}px)`, transformOrigin: "0 0",
        fontFamily: font === "cav" ? FONT.cav : FONT.hand, fontSize: size, lineHeight: 1.2, color, textAlign: align }}>
        {lines.map((l, i) => <div key={i}>{rich(l, SK.yellow)}</div>)}
      </div>
    );
  };

// Server / machine box. bar = chunk strip that fills (or drains) between values.
export const SkNode: React.FC<{ x: number; y: number; name: string; sub?: string; at?: number; w?: number; h?: number; kind?: "node" | "master" | "client";
  bar?: { from: number; to: number; at: number; dur?: number; total?: number }; tag?: string; deadAt?: number; deadText?: string; color?: string }> =
  ({ x, y, name, sub, at = 0, w = 170, h = 120, kind = "node", bar, tag, deadAt, deadText = "DEAD", color = SK.ink }) => {
    const t = useSec();
    const p = (t - at) / 0.55;
    const sc = p <= 0 ? 0 : easeOutBack(p), o = Math.min(1, sc * 2.5), lab = clamp((t - at - 0.35) / 0.25);
    const dead = deadAt !== undefined && t >= deadAt;
    const total = bar?.total ?? 8;
    let filled = 0;
    if (bar) { const q = clamp((t - bar.at) / (bar.dur ?? 0.8)); filled = Math.round(bar.from + (bar.to - bar.from) * q); }
    const ring = kind === "master" ? `0 0 0 6px ${SK.bg}, 0 0 0 8.5px ${color}` : "none";
    const xs = dead ? easeOutBack((t - (deadAt as number)) / 0.4) : 0;
    return (
      <div style={{ position: "absolute", left: x, top: y, width: w, height: h, transform: `scale(${sc})`, opacity: o, transformOrigin: "50% 50%" }}>
        <div style={{ position: "absolute", inset: 0, border: `2.5px solid ${color}`, borderRadius: kind === "client" ? 10 : 14, background: SK.panel, boxShadow: ring, opacity: dead ? 0.55 : 1 }}>
          <div style={{ position: "absolute", left: 14, top: 10, fontFamily: FONT.mono, fontWeight: 700, fontSize: 17, color, opacity: lab }}>{name}</div>
          {sub ? <div style={{ position: "absolute", left: 14, top: 36, fontFamily: FONT.mono, fontSize: 11, color: SK.dim, opacity: lab }}>{sub}</div> : null}
          {kind === "master" ? <div style={{ position: "absolute", left: 14, top: 58, display: "flex", gap: 6 }}>{[0,1,2,3,4].map((i) => <div key={i} style={{ width: 9, height: 9, borderRadius: 5, background: SK.yellow }} />)}</div> : null}
          {tag ? <div style={{ position: "absolute", right: 10, top: 8, fontFamily: FONT.mono, fontSize: 10, color: SK.dim, opacity: lab }}>{tag}</div> : null}
          {bar ? <div style={{ position: "absolute", left: 14, bottom: 14, display: "flex", gap: 4, opacity: lab }}>
            {Array.from({ length: total }).map((_, i) => <div key={i} style={{ width: 11, height: 8, borderRadius: 2, background: i < filled ? SK.green : "transparent", border: i < filled ? "none" : `1.5px solid ${SK.gray}`, boxSizing: "border-box" }} />)}
          </div> : null}
        </div>
        {dead ? <svg width={w} height={h} style={{ position: "absolute", inset: 0, transform: `scale(${xs})`, transformOrigin: "50% 50%" }}>
          <line x1={w / 2 - 35} y1={h / 2 - 35} x2={w / 2 + 35} y2={h / 2 + 35} stroke={SK.red} strokeWidth={9} strokeLinecap="round" />
          <line x1={w / 2 + 35} y1={h / 2 - 35} x2={w / 2 - 35} y2={h / 2 + 35} stroke={SK.red} strokeWidth={9} strokeLinecap="round" />
        </svg> : null}
        {dead ? <div style={{ position: "absolute", left: 0, top: h + 12, fontFamily: FONT.mono, fontSize: 15, color: SK.red, background: "rgba(255,59,48,.12)", padding: "4px 10px", borderRadius: 6, whiteSpace: "nowrap", opacity: clamp((t - (deadAt as number) - 0.3) / 0.25) }}>{deadText}</div> : null}
      </div>
    );
  };

type Pt = [number, number];
const quad = (a: Pt, c: Pt, b: Pt, p: number): Pt => [(1 - p) * (1 - p) * a[0] + 2 * (1 - p) * p * c[0] + p * p * b[0], (1 - p) * (1 - p) * a[1] + 2 * (1 - p) * p * c[1] + p * p * b[1]];
const ctrl = (a: Pt, b: Pt, bend: number): Pt => { const mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2, dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1; return [mx - (dy / l) * bend, my + (dx / l) * bend]; };

// Hand-drawn arrow that draws itself. bend curves it. label = { x, y, text } shows when the pen finishes.
export const SkArrow: React.FC<{ from: Pt; to: Pt; at?: number; dur?: number; bend?: number; color?: string; dashed?: boolean; width?: number;
  label?: { x: number; y: number; text: string; color?: string; size?: number; w?: number } }> =
  ({ from, to, at = 0, dur = 0.7, bend = 0, color = SK.ink, dashed = false, width = 2.5, label }) => {
    const t = useSec();
    const p = easeIO((t - at) / dur);
    if (t < at) return null;
    const c = ctrl(from, to, bend);
    const d = `M ${from[0]} ${from[1]} Q ${c[0]} ${c[1]} ${to[0]} ${to[1]}`;
    const pt = quad(from, c, to, p);
    const tx = 2 * (1 - p) * (c[0] - from[0]) + 2 * p * (to[0] - c[0]), ty = 2 * (1 - p) * (c[1] - from[1]) + 2 * p * (to[1] - c[1]);
    const ang = (Math.atan2(ty, tx) * 180) / Math.PI;
    const id = ("skm" + from.join("_") + "_" + to.join("_") + "_" + at).replace(/[^a-zA-Z0-9_]/g, "_");
    const lo = clamp((t - at - dur * 0.8) / 0.25);
    return (
      <>
        <svg width={1280} height={720} style={{ position: "absolute", left: 0, top: 0 }} filter="url(#sk-wobble)">
          <defs><mask id={id}><path d={d} pathLength={100} stroke="#fff" strokeWidth={width + 6} fill="none" strokeDasharray="100" strokeDashoffset={100 * (1 - p)} /></mask></defs>
          <g mask={`url(#${id})`}><path d={d} stroke={color} strokeWidth={width} fill="none" strokeLinecap="round" strokeDasharray={dashed ? "10 8" : undefined} /></g>
          <polygon points="0,0 -16,-7 -16,7" fill={color} opacity={Math.min(1, p * 8)} transform={`translate(${pt[0]} ${pt[1]}) rotate(${ang})`} />
        </svg>
        {label ? <div style={{ position: "absolute", left: label.x, top: label.y, width: label.w ?? 360, fontFamily: FONT.hand, fontSize: label.size ?? 24, color: label.color ?? color, opacity: lo }}>{label.text}</div> : null}
      </>
    );
  };

// A dot travelling along the same curve as an arrow (request, data, heartbeat). Give it the same from/to/bend.
export const SkPacket: React.FC<{ from: Pt; to: Pt; at?: number; dur?: number; bend?: number; color?: string; r?: number }> =
  ({ from, to, at = 0, dur = 0.55, bend = 0, color = SK.yellow, r = 7 }) => {
    const t = useSec();
    const q = (t - at) / dur;
    if (q < 0 || q > 1) return null;
    const pt = quad(from, ctrl(from, to, bend), to, easeIO(q));
    return <div style={{ position: "absolute", left: pt[0] - r, top: pt[1] - r, width: r * 2, height: r * 2, borderRadius: r, background: color }} />;
  };

type Line = { k?: "cmd" | "out" | "red" | "yel" | "grn" | "wht"; t: string };
const LCOL: Record<string, string> = { cmd: SK.green, out: SK.dim, red: SK.red, yel: SK.yellow, grn: SK.green, wht: SK.ink };
// Terminal "receipt": lines are typed one after another. Make every claim look like a real session.
export const SkTerminal: React.FC<{ x: number; y: number; w?: number; h?: number; title?: string; lines: Line[]; at?: number; cps?: number }> =
  ({ x, y, w = 800, h = 380, title = "terminal", lines, at = 0, cps = 38 }) => {
    const t = useSec();
    const o = clamp((t - at) / 0.3);
    let cur = at + 0.3;
    const rows = lines.map((l) => { const kind = l.k ?? "out"; const start = cur; const len = l.t.length + (kind === "cmd" ? 2 : 0); const dur = kind === "cmd" ? len / cps : 0.22; cur = start + dur + 0.25; return { l, kind, start, dur, len }; });
    const blink = Math.floor(t * 2) % 2 === 0;
    return (
      <div style={{ position: "absolute", left: x, top: y, width: w, height: h, border: "2px solid #2a2a2a", borderRadius: 10, background: "#000", opacity: o, overflow: "hidden" }}>
        <div style={{ height: 30, background: "#131313", borderBottom: "1px solid #222", display: "flex", alignItems: "center", gap: 8, padding: "0 12px" }}>
          {["#ff5f57", "#febc2e", "#28c840"].map((c) => <div key={c} style={{ width: 11, height: 11, borderRadius: 6, background: c, opacity: 0.7 }} />)}
          <div style={{ fontFamily: FONT.mono, fontSize: 12, color: SK.dim, marginLeft: 8 }}>{title}</div>
        </div>
        <div style={{ padding: "16px 24px", fontFamily: FONT.mono, fontSize: 16.5, lineHeight: 1.85, whiteSpace: "pre" }}>
          {rows.map((r, i) => {
            if (t < r.start) return null;
            const shown = r.kind === "cmd" ? Math.min(r.len, Math.floor((t - r.start) * cps)) : r.len;
            const text = r.kind === "cmd" ? ("$ " + r.l.t).slice(0, shown) : r.l.t;
            const last = i === rows.length - 1 || t < rows[i + 1].start;
            return <div key={i} style={{ color: LCOL[r.kind] }}>{text}{last && blink ? <span style={{ color: SK.green }}>▌</span> : null}</div>;
          })}
        </div>
      </div>
    );
  };

// Red X + chip: something failed.  Put it on the thing that broke.
export const SkStamp: React.FC<{ x: number; y: number; text?: string; at?: number; size?: number }> = ({ x, y, text, at = 0, size = 70 }) => {
  const t = useSec();
  const s = (t - at) <= 0 ? 0 : easeOutBack((t - at) / 0.35);
  return (
    <div style={{ position: "absolute", left: x - size / 2, top: y - size / 2, width: size }}>
      <svg width={size} height={size} style={{ transform: `scale(${s})`, transformOrigin: "50% 50%" }}>
        <line x1={6} y1={6} x2={size - 6} y2={size - 6} stroke={SK.red} strokeWidth={9} strokeLinecap="round" />
        <line x1={size - 6} y1={6} x2={6} y2={size - 6} stroke={SK.red} strokeWidth={9} strokeLinecap="round" />
      </svg>
      {text ? <div style={{ marginTop: 8, marginLeft: size / 2, transform: "translateX(-50%)", width: "max-content", fontFamily: FONT.mono, fontSize: 15, color: SK.red, background: "rgba(255,59,48,.12)", padding: "4px 10px", borderRadius: 6, opacity: clamp((t - at - 0.3) / 0.25) }}>{text}</div> : null}
    </div>
  );
};

// Trade-off ledger: what you lose, what you get, then a one-line verdict.
export const SkLedger: React.FC<{ lose: string[]; get: string[]; verdict?: string; at?: number; y?: number }> = ({ lose, get, verdict, at = 0, y = 150 }) => {
  const t = useSec();
  const rows = Math.max(lose.length, get.length);
  const div = clamp((t - at - rows * 0.5 - 0.3) / 0.5);
  return (
    <>
      <div style={{ position: "absolute", left: 120, top: y, fontFamily: FONT.mono, fontSize: 16, letterSpacing: 3, color: SK.red, opacity: clamp((t - at) / 0.3) }}>YOU LOSE</div>
      <div style={{ position: "absolute", left: 700, top: y, fontFamily: FONT.mono, fontSize: 16, letterSpacing: 3, color: SK.green, opacity: clamp((t - at) / 0.3) }}>YOU GET</div>
      {[0, 1].map((col) => (col === 0 ? lose : get).map((s, i) => {
        const o = clamp((t - at - 0.3 - i * 0.5) / 0.3);
        return <div key={col + "_" + i} style={{ position: "absolute", left: col === 0 ? 120 : 700, top: y + 38 + i * 52, width: 520, fontFamily: FONT.hand, fontSize: 28, color: SK.ink, opacity: o, transform: `translateX(${(1 - o) * -10}px)` }}>
          <span style={{ color: col === 0 ? SK.red : SK.green, marginRight: 10 }}>{col === 0 ? "×" : "✓"}</span>{s}</div>;
      }))}
      <svg width={1280} height={720} style={{ position: "absolute", left: 0, top: 0 }} filter="url(#sk-wobble)">
        <line x1={120} y1={y + 320} x2={120 + 1040 * div} y2={y + 320} stroke={SK.ink} strokeWidth={2.5} strokeLinecap="round" />
      </svg>
      {verdict ? <div style={{ position: "absolute", left: 120, top: y + 345, width: 760, fontFamily: FONT.hand, fontSize: 30, lineHeight: 1.35, color: SK.ink, opacity: clamp((t - at - rows * 0.5 - 0.9) / 0.4) }}>{rich(verdict, SK.yellow)}</div> : null}
    </>
  );
};

// The deadpan doodle character. mood: calm | worried | dead
export const SkDoodle: React.FC<{ x: number; y: number; mood?: "calm" | "worried" | "dead"; at?: number; label?: string; s?: number }> = ({ x, y, mood = "calm", at = 0, label, s = 1 }) => {
  const t = useSec();
  const sc = (t - at) <= 0 ? 0 : easeOutBack((t - at) / 0.5);
  const st = { stroke: SK.ink, strokeWidth: 3, fill: "none", strokeLinecap: "round" as const };
  const bob = Math.sin(t * 2) * 2;
  return (
    <div style={{ position: "absolute", left: x, top: y, transform: `scale(${sc * s})`, transformOrigin: "50% 100%" }}>
      <svg width={130} height={150} viewBox="0 0 130 150" filter="url(#sk-wobble)" style={{ transform: `translateY(${bob}px)` }}>
        <ellipse cx={65} cy={50} rx={42} ry={45} {...st} />
        {mood === "calm" ? <><path d="M 40 48 Q 49 54 58 48" {...st} /><path d="M 72 48 Q 81 54 90 48" {...st} /><path d="M 52 70 Q 65 80 78 70" {...st} /></> : null}
        {mood === "worried" ? <><circle cx={49} cy={50} r={3.2} fill={SK.ink} /><circle cx={81} cy={50} r={3.2} fill={SK.ink} /><path d="M 40 38 L 58 34" {...st} /><path d="M 72 34 L 90 38" {...st} /><path d="M 52 76 Q 65 66 78 76" {...st} /></> : null}
        {mood === "dead" ? <><path d="M 42 42 L 56 56 M 56 42 L 42 56 M 74 42 L 88 56 M 88 42 L 74 56" {...st} /><path d="M 54 74 H 76" {...st} /></> : null}
        <path d="M 40 150 L 40 110 Q 65 100 90 110 L 90 150" {...st} />
        <path d="M 38 112 Q 20 120 14 140 M 92 112 Q 110 120 116 140" {...st} />
      </svg>
      {label ? <div style={{ textAlign: "center", fontFamily: FONT.mono, fontSize: 15, color: SK.dim, marginTop: 4 }}>{label}</div> : null}
    </div>
  );
};
