// Captions timed to the voice. Words are spread across the scene's speaking window from timings.ts.
import React from "react";
import { Easing, interpolate, useCurrentFrame } from "remotion";
import { fitFontSize } from "./text";
import { timings } from "./timings";

// Longer words take longer to say; commas and full stops add a pause.
const weightOf = (w: string) =>
  Math.max(2, w.replace(/[^A-Za-z0-9$%']/g, "").length + 1) + (/[,;:]$/.test(w) ? 3 : 0) + (/[.!?]["')]*$/.test(w) ? 6 : 0);

export const Captions: React.FC<{ text: string; scene?: number; from?: number; dur?: number; perChunk?: number;
  x?: number; y?: number; w?: number; h?: number; max?: number; min?: number; color?: string;
  markColor?: string; markInk?: string; weight?: number }> = ({
  text, scene, from, dur, perChunk = 3, x = 540, y = 1400, w = 940, h = 260, max = 96, min = 72,
  color = "#ffffff", markColor = "#ffd400", markInk = "#111111", weight = 900 }) => {
  const f = useCurrentFrame();
  const sc = scene !== undefined ? (timings as any)?.scenes?.[scene] : undefined;
  const start: number = from ?? sc?.speakFrom ?? 0;
  const length: number = dur ?? sc?.speakFor ?? 60;
  const words = text.split(/\s+/).filter(Boolean);
  if (!words.length || f < start - 4 || f > start + length + 10) return null;

  const wts = words.map(weightOf);
  const total = wts.reduce((a, b) => a + b, 0);
  let acc = 0;
  const starts = wts.map((wt) => { const s = acc / total; acc += wt; return s; });

  const chunks: number[][] = [];
  let cur: number[] = [];
  words.forEach((wd, i) => {
    cur.push(i);
    const stop = /[.!?]["')]*$/.test(wd) || (/[,;:]$/.test(wd) && cur.length >= 2);
    if (cur.length >= perChunk || stop) { chunks.push(cur); cur = []; }
  });
  if (cur.length) chunks.push(cur);

  const t = Math.max(0, Math.min(0.9999, (f - start) / length));
  let active = 0;
  starts.forEach((s, i) => { if (s <= t) active = i; });
  const chunk = chunks.find((c) => c.includes(active)) ?? chunks[0];

  const longest = chunks.map((c) => c.map((i) => words[i]).join(" ")).reduce((a, b) => (b.length > a.length ? b : a), "");
  const size = fitFontSize(longest, w, h, max, min);
  const chunkStart = start + length * starts[chunk[0]];
  const pop = interpolate(f, [chunkStart, chunkStart + 5], [0, 1], {
    extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.bezier(0.16, 1, 0.3, 1) });

  return (
    <div style={{ position: "absolute", left: x - w / 2, top: y - h / 2, width: w, height: h, display: "flex",
      alignItems: "center", justifyContent: "center" }}>
      <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "center", columnGap: size * 0.26,
        rowGap: size * 0.06, fontSize: size, fontWeight: weight, lineHeight: 1.08, opacity: Math.min(1, pop * 3),
        transform: `scale(${0.92 + 0.08 * pop})` }}>
        {chunk.map((i) => {
          const on = i === active;
          return (
            <span key={i} style={{ display: "inline-block", padding: "0 0.1em", color: on ? markInk : color,
              backgroundColor: on ? markColor : "transparent", opacity: i > active ? 0.6 : 1 }}>{words[i]}</span>
          );
        })}
      </div>
    </div>
  );
};
