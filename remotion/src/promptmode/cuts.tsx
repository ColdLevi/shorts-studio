// Cuts between two scenes. The caller drives `progress` from 0 to 1 over 8 to 14 frames.
import React from "react";
import { AbsoluteFill, random, useVideoConfig } from "remotion";

const clamp = (v: number) => Math.max(0, Math.min(1, v));
const out = (t: number) => 1 - Math.pow(1 - t, 3);
const inOut = (t: number) => (t < 0.5 ? 2 * t * t : 1 - 2 * (1 - t) * (1 - t));
const peak = (t: number) => Math.sin(Math.PI * t); // 0, then 1 in the middle, then 0

type Pair = { from: React.ReactNode; to: React.ReactNode; progress: number };

// The next scene opens like a lens from a point. Good for a reveal or an answer.
export const IrisWipe: React.FC<Pair & { x?: number; y?: number; ring?: string }> = ({
  from, to, progress, x, y, ring = "#ffffff" }) => {
  const { width, height } = useVideoConfig();
  const p = out(clamp(progress));
  const cx = x ?? width / 2, cy = y ?? height / 2;
  const maxR = Math.hypot(Math.max(cx, width - cx), Math.max(cy, height - cy));
  const r = p * maxR;
  return (
    <AbsoluteFill>
      <AbsoluteFill>{from}</AbsoluteFill>
      {p > 0 ? <AbsoluteFill style={{ clipPath: `circle(${r}px at ${cx}px ${cy}px)` }}>{to}</AbsoluteFill> : null}
      {p > 0 && p < 1 ? (
        <div style={{ position: "absolute", left: cx - r, top: cy - r, width: r * 2, height: r * 2,
          borderRadius: "50%", boxSizing: "border-box", border: `${4 + 12 * (1 - p)}px solid ${ring}` }} />
      ) : null}
    </AbsoluteFill>
  );
};

// Camera whips sideways with blur and lands on the next scene. Good for time jumps and next points.
export const WhipPan: React.FC<Pair & { direction?: "left" | "right" }> = ({
  from, to, progress, direction = "left" }) => {
  const { width } = useVideoConfig();
  const p = clamp(progress);
  const sign = direction === "left" ? -1 : 1;
  const shift = inOut(p) * width * sign;
  const blur = peak(p) * 28;
  return (
    <AbsoluteFill style={{ overflow: "hidden" }}>
      <AbsoluteFill style={{ transform: `translateX(${shift}px)`, filter: `blur(${blur}px)` }}>{from}</AbsoluteFill>
      <AbsoluteFill style={{ transform: `translateX(${shift - width * sign}px)`, filter: `blur(${blur}px)` }}>{to}</AbsoluteFill>
    </AbsoluteFill>
  );
};

// A white flash hides the swap, with a small punch. Good for a shock or a key number.
export const FlashCut: React.FC<Pair & { color?: string }> = ({ from, to, progress, color = "#ffffff" }) => {
  const p = clamp(progress);
  const flash = 1 - Math.abs(p - 0.5) * 2;
  return (
    <AbsoluteFill style={{ overflow: "hidden" }}>
      <AbsoluteFill style={{ transform: `scale(${1 + 0.06 * flash})` }}>{p < 0.5 ? from : to}</AbsoluteFill>
      <AbsoluteFill style={{ backgroundColor: color, opacity: Math.pow(flash, 1.5) }} />
    </AbsoluteFill>
  );
};

// Fly into the old scene and come out of the new one. Good for starting a new topic.
export const ZoomThrough: React.FC<Pair> = ({ from, to, progress }) => {
  const p = clamp(progress);
  const e = inOut(p);
  const mix = clamp((p - 0.35) / 0.3);
  const blur = peak(p) * 16;
  return (
    <AbsoluteFill style={{ overflow: "hidden", backgroundColor: "#000000" }}>
      <AbsoluteFill style={{ transform: `scale(${1 + 1.2 * e})`, opacity: 1 - mix, filter: `blur(${blur}px)` }}>{from}</AbsoluteFill>
      <AbsoluteFill style={{ transform: `scale(${0.6 + 0.4 * e})`, opacity: mix, filter: `blur(${blur}px)` }}>{to}</AbsoluteFill>
    </AbsoluteFill>
  );
};

// The picture tears into strips that slide and flip to the next scene. Good for a twist or contrast.
export const GlitchCut: React.FC<Pair & { strips?: number; seed?: string }> = ({
  from, to, progress, strips = 7, seed = "glitch" }) => {
  const { height } = useVideoConfig();
  const p = clamp(progress);
  const amp = peak(p) * 140;
  const step = Math.floor(p * 12);
  const h = height / strips;
  return (
    <AbsoluteFill style={{ overflow: "hidden", backgroundColor: "#000000" }}>
      {Array.from({ length: strips }, (_, i) => {
        const flipAt = 0.3 + 0.4 * random(seed + "f" + i);
        const dx = (random(seed + i + "_" + step) - 0.5) * 2 * amp;
        return (
          <AbsoluteFill key={i} style={{ clipPath: `inset(${i * h}px 0 ${height - (i + 1) * h}px 0)`,
            transform: `translateX(${dx}px)` }}>
            {p < flipAt ? from : to}
          </AbsoluteFill>
        );
      })}
    </AbsoluteFill>
  );
};
