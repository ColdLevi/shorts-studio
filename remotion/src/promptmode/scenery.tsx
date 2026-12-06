import React from "react";
import { random, useCurrentFrame } from "remotion";

// Plants, grass and snow for 2D scenes. All motion comes from the frame number.
const mix = (a: string, b: string, t: number) => {
  const p = (s: string) => [1, 3, 5].map((i) => parseInt(s.slice(i, i + 2), 16));
  const [x, y] = [p(a), p(b)];
  return "#" + x.map((v, i) => Math.round(v + (y[i] - v) * t).toString(16).padStart(2, "0")).join("");
};

export type SnowfallProps = {
  width: number; height: number;
  count?: number;      // flakes per layer, default 70
  wind?: number;       // sideways drift, default 1; use 0 for still air
  speed?: number;      // fall speed, default 1
  seed?: string;
};
// Three layers of flakes: far ones small and slow, near ones large, soft and fast.
export const Snowfall: React.FC<SnowfallProps> = ({ width, height, count = 70, wind = 1, speed = 1, seed = "snow" }) => {
  const f = useCurrentFrame();
  const flakes: React.ReactNode[] = [];
  for (let l = 0; l < 3; l++) {
    const depth = l / 2;                                   // 0 far, 1 near
    const r = 2.5 + depth * 7, fall = (2.2 + depth * 5.5) * speed, op = 0.5 + depth * 0.4;
    for (let i = 0; i < count; i++) {
      const k = seed + l + "_" + i;
      const x0 = random(k + "x") * (width + 200) - 100, y0 = random(k + "y") * (height + 100);
      const sway = Math.sin(f * (0.02 + random(k + "s") * 0.03) + random(k + "p") * 6.28) * (14 + depth * 26);
      const y = (y0 + f * fall) % (height + 100) - 50;
      const x = x0 + sway + f * wind * (0.6 + depth * 1.6);
      flakes.push(<circle key={k} cx={((x % (width + 200)) + width + 200) % (width + 200) - 100} cy={y} r={r * (0.7 + random(k + "r") * 0.6)}
        fill="#ffffff" opacity={op} filter={depth > 0.9 ? "url(#snowblur)" : undefined} />);
    }
  }
  return (
    <svg width={width} height={height} style={{ position: "absolute", inset: 0, pointerEvents: "none" }}>
      <defs><filter id="snowblur"><feGaussianBlur stdDeviation="2.5" /></filter></defs>
      {flakes}
    </svg>
  );
};

export type ForestProps = {
  width: number; height: number;
  kind?: "pine" | "leafy";   // pine = conifers, leafy = broadleaf trees
  baseY?: number;            // y of the ground line of the nearest row, default height * 0.8
  rows?: number;             // rows of trees receding into mist, default 4
  density?: number;          // trees per row, default 9
  snow?: number;             // 0 to 1: snow on the branches, default 0
  light?: string;            // sunlit colour of the leaves
  shade?: string;            // shaded colour
  mist?: string;             // colour the far rows fade into
  sway?: number;            // wind movement in pixels, default 6
  ground?: string;           // colour of the ground under the trees; default snow white or dark green
  seed?: string;
};
// Layered trees with light on the left and shade on the right. Far rows are small, pale and misty.
export const Forest: React.FC<ForestProps> = ({ width, height, kind = "pine", baseY, rows = 4, density = 9, snow = 0,
  light = kind === "pine" ? "#3f7d4e" : "#6fa83a", shade = kind === "pine" ? "#173d2c" : "#2c5a24", mist = "#c9d9e6", sway = 6, ground, seed = "forest" }) => {
  const f = useCurrentFrame();
  const base = baseY ?? height * 0.8;
  const out: React.ReactNode[] = [];
  const farY = base - height * 0.09 * rows;
  const floor = ground ?? (snow > 0 ? mix("#ffffff", mist, 0.12) : mix(shade, "#2a3a1c", 0.4));
  out.push(<rect key="floor" x={0} y={farY} width={width} height={height - farY} fill={floor} />);
  for (let row = 0; row < rows; row++) {
    const near = rows === 1 ? 1 : row / (rows - 1);          // 0 far, 1 near
    const haze = (1 - near) * 0.75;
    const lit = mix(light, mist, haze), dark = mix(shade, mist, haze);
    const y = base - (1 - near) * height * 0.09 * rows;
    const size = 150 + near * 330;
    const n = Math.round(density * (1.5 - near * 0.7));
    for (let i = 0; i < n; i++) {
      const k = seed + row + "_" + i;
      const x = (i + random(k + "x") * 0.8) * (width / n) - 40;
      const h = size * (0.75 + random(k + "h") * 0.6), w = h * (kind === "pine" ? 0.42 : 0.62);
      const sw = Math.sin(f * 0.03 + random(k + "p") * 6.28) * sway * near;
      const gid = k + "g";
      if (kind === "pine") {
        const tiers = 5;
        out.push(
          <g key={k} transform={`translate(${x},${y})`}>
            <defs><linearGradient id={gid} x1="0" x2="1"><stop offset="0" stopColor={lit} /><stop offset="0.55" stopColor={mix(lit, dark, 0.5)} /><stop offset="1" stopColor={dark} /></linearGradient></defs>
            <rect x={-w * 0.04} y={-h * 0.12} width={w * 0.08} height={h * 0.14} fill={dark} />
            {Array.from({ length: tiers }).map((_, t) => {
              const top = -h + (t * h * 0.8) / tiers, bot = -h * 0.12 - (tiers - 1 - t) * h * 0.1 + 0;
              const half = (w / 2) * (0.35 + (t / (tiers - 1)) * 0.65), ty = -h + (t * h * 0.78) / tiers, by = ty + h * 0.34;
              return (
                <g key={t} transform={`translate(${sw * (1 - t / tiers)},0)`}>
                  <path d={`M0 ${ty} L${half} ${by} Q0 ${by + h * 0.04} ${-half} ${by} Z`} fill={`url(#${gid})`} />
                  {snow > 0 && <path d={`M0 ${ty} L${half * 0.72} ${ty + (by - ty) * 0.62} Q${half * 0.2} ${ty + (by - ty) * 0.5} 0 ${ty + (by - ty) * 0.7} Q${-half * 0.3} ${ty + (by - ty) * 0.5} ${-half * 0.72} ${ty + (by - ty) * 0.62} Z`}
                    fill="#f4f8fc" opacity={snow * (0.6 + near * 0.4)} />}
                </g>
              );
            })}
          </g>
        );
      } else {
        const blobs = 6;
        out.push(
          <g key={k} transform={`translate(${x},${y})`}>
            <defs><radialGradient id={gid} cx="0.32" cy="0.28" r="0.8"><stop offset="0" stopColor={lit} /><stop offset="1" stopColor={dark} /></radialGradient></defs>
            <path d={`M${-w * 0.05} 0 L${-w * 0.03} ${-h * 0.5} L${w * 0.03} ${-h * 0.5} L${w * 0.05} 0 Z`} fill={mix("#4a3626", mist, haze)} />
            <ellipse cx={w * 0.12} cy={0} rx={w * 0.5} ry={h * 0.04} fill="#000" opacity={0.18 * near} />
            <g transform={`translate(${sw},0)`}>
              {Array.from({ length: blobs }).map((_, b) => {
                const a = (b / blobs) * 6.28 + random(k + b) * 1.2;
                const bx = Math.cos(a) * w * 0.28 * (b ? 1 : 0), by = -h * 0.66 + Math.sin(a) * h * 0.2 * (b ? 1 : 0);
                return <circle key={b} cx={bx} cy={by} r={w * (0.3 + random(k + "r" + b) * 0.12)} fill={`url(#${gid})`} />;
              })}
            </g>
          </g>
        );
      }
    }
    out.push(<rect key={"m" + row} x={0} y={y - size * 0.1} width={width} height={height} fill={mist} opacity={0.08 * (1 - near) + 0.02} />);
  }
  return <svg width={width} height={height} style={{ position: "absolute", inset: 0 }}>{out}</svg>;
};

export type MeadowProps = {
  width: number; height: number;
  baseY?: number;           // top of the nearest grass, default height * 0.75
  grass?: string;           // base grass colour
  flowers?: string[];       // colours of wild flowers; empty array for none
  sway?: number;            // wind in pixels, default 10
  seed?: string;
};
// Rolling hills with swaying blades in front and scattered flowers.
export const Meadow: React.FC<MeadowProps> = ({ width, height, baseY, grass = "#5b9a3a", flowers = ["#f2d64b", "#ffffff", "#e5647a"], sway = 10, seed = "meadow" }) => {
  const f = useCurrentFrame();
  const top = baseY ?? height * 0.75;
  const out: React.ReactNode[] = [];
  for (let h = 0; h < 3; h++) {
    const t = h / 2, y0 = top - (2 - h) * 90 - 60;
    const c = mix(mix(grass, "#bcd6e8", (1 - t) * 0.55), "#1d3a14", t * 0.2);
    let d = `M0 ${height} L0 ${y0}`;
    for (let x = 0; x <= width; x += 60) d += ` L${x} ${y0 + Math.sin(x * 0.006 + h * 2.1) * 55 + Math.sin(x * 0.017 + h) * 18}`;
    out.push(<path key={"h" + h} d={d + ` L${width} ${height} Z`} fill={c} />);
  }
  for (let i = 0; i < 220; i++) {
    const k = seed + i, t = random(k + "d"), x = random(k + "x") * width, y = top + t * (height - top);
    const hgt = 40 + t * 120, lean = Math.sin(f * 0.05 + x * 0.01 + random(k) * 3) * sway * (0.4 + t);
    const col = mix(mix(grass, "#e8f3c0", random(k + "c") * 0.4), "#1d3a14", (1 - t) * 0.2);
    out.push(<path key={k} d={`M${x - 5} ${y} Q${x + lean * 0.4} ${y - hgt * 0.6} ${x + lean} ${y - hgt} Q${x + lean * 0.4 + 5} ${y - hgt * 0.55} ${x + 5} ${y} Z`} fill={col} />);
    if (flowers.length && random(k + "f") > 0.86)
      out.push(<circle key={k + "f"} cx={x + lean} cy={y - hgt} r={5 + t * 8} fill={flowers[Math.floor(random(k + "q") * flowers.length)]} />);
  }
  return <svg width={width} height={height} style={{ position: "absolute", inset: 0 }}>{out}</svg>;
};
