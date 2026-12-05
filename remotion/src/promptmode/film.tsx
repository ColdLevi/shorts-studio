// Film-style cuts and effects. Every value comes from props, so the caller drives them by frame.
import React from "react";
import { AbsoluteFill, useVideoConfig } from "remotion";

const clamp = (v: number) => Math.max(0, Math.min(1, v));

// Something passes in front of the camera and the next scene appears behind it.
export const PillarWipe: React.FC<{ from: React.ReactNode; to: React.ReactNode; progress: number;
  thickness?: number; color?: string; occluder?: React.ReactNode }> = ({ from, to, progress, thickness = 460,
  color = "#171310", occluder }) => {
  const { width } = useVideoConfig();
  const p = clamp(progress);
  const left = width - p * (width + thickness);
  const edge = Math.max(0, left + thickness / 2); // new scene shows to the right of the pillar's middle
  const seam = p >= 1 ? 0 : p <= 0 ? width : edge;
  return (
    <AbsoluteFill>
      <AbsoluteFill>{from}</AbsoluteFill>
      <AbsoluteFill style={{ clipPath: `inset(0 0 0 ${seam}px)` }}>{to}</AbsoluteFill>
      {p > 0 && p < 1 ? (
        <div style={{ position: "absolute", top: 0, bottom: 0, left, width: thickness }}>
          {occluder ?? (
            <div style={{ width: "100%", height: "100%", background:
              `linear-gradient(90deg, #000 0%, ${color} 30%, ${color} 55%, #000 100%)`,
              boxShadow: "0 0 60px 20px rgba(0,0,0,0.45)" }} />
          )}
        </div>
      ) : null}
    </AbsoluteFill>
  );
};

// The scene we were watching turns out to be a small picture inside a bigger world.
export const PullBack: React.FC<{ inner: React.ReactNode; world: React.ReactNode; progress: number;
  screen?: { x: number; y: number; width: number } }> = ({ inner, world, progress,
  screen = { x: 330, y: 760, width: 420 } }) => {
  const { width, height } = useVideoConfig();
  const k = screen.width / width;
  const full = 1 / k;
  const s = Math.pow(full, 1 - clamp(progress));
  const follow = (s - 1) / (full - 1);
  const tx = -screen.x * full * follow;
  const ty = -screen.y * full * follow;
  return (
    <AbsoluteFill style={{ overflow: "hidden", background: "#000" }}>
      <AbsoluteFill style={{ transformOrigin: "0 0", transform: `translate(${tx}px, ${ty}px) scale(${s})` }}>
        <AbsoluteFill>{world}</AbsoluteFill>
        <div style={{ position: "absolute", left: screen.x, top: screen.y, width: screen.width,
          height: height * k, overflow: "hidden" }}>
          <div style={{ width, height, position: "relative", transformOrigin: "0 0", transform: `scale(${k})` }}>
            {inner}
          </div>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// Old curved-glass television. amount 0 to 1; punch is a short zoom kick, 0 to 1.
export const CrtScreen: React.FC<{ children: React.ReactNode; amount?: number; punch?: number }> = ({
  children, amount = 1, punch = 0 }) => {
  const { width: w, height: h } = useVideoConfig();
  const a = clamp(amount);
  const bx = 55 * a, by = 70 * a; // how far the corners pull in
  const glass = `path("M ${bx} ${by} Q ${w / 2} ${-by * 0.6} ${w - bx} ${by} Q ${w + bx * 0.6} ${h / 2} ` +
    `${w - bx} ${h - by} Q ${w / 2} ${h + by * 0.6} ${bx} ${h - by} Q ${-bx * 0.6} ${h / 2} ${bx} ${by} Z")`;
  return (
    <AbsoluteFill style={{ background: "#050505" }}>
      <AbsoluteFill style={{ clipPath: a > 0 ? glass : undefined }}>
        <AbsoluteFill style={{ transform: `scale(${1 + 0.04 * a + 0.12 * clamp(punch)})`,
          filter: `saturate(${1 + 0.25 * a}) contrast(${1 + 0.1 * a})` }}>
          {children}
        </AbsoluteFill>
        <AbsoluteFill style={{ opacity: 0.35 * a, background:
          "repeating-linear-gradient(0deg, rgba(0,0,0,0.9) 0px, rgba(0,0,0,0) 3px, rgba(0,0,0,0) 6px)" }} />
        <AbsoluteFill style={{ opacity: a, background:
          "radial-gradient(ellipse at 50% 50%, rgba(0,0,0,0) 52%, rgba(0,0,0,0.82) 100%)" }} />
        <AbsoluteFill style={{ opacity: a, background:
          "radial-gradient(ellipse 60% 25% at 32% 18%, rgba(255,255,255,0.16), rgba(255,255,255,0) 70%)" }} />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
