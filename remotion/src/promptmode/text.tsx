// Text that always fits its box and animates from the frame. No packages needed.
import React from "react";
import { Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";

const ease = Easing.bezier(0.16, 1, 0.3, 1);
const prog = (f: number, from: number, dur: number) =>
  interpolate(f, [from, from + dur], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: ease });

// How many lines `text` needs at `size` in a box `w` wide. Bold sans is about 0.56em per character.
const linesAt = (text: string, size: number, w: number) => {
  const per = Math.max(1, Math.floor(w / (size * 0.56)));
  let lines = 1, cur = 0;
  for (const word of text.split(/\s+/).filter(Boolean)) {
    if (word.length > per) return Infinity;
    if (cur === 0) cur = word.length;
    else if (cur + 1 + word.length <= per) cur += 1 + word.length;
    else { lines++; cur = word.length; }
  }
  return lines;
};

// Biggest font size, from max down to min, where the text fits a w by h box.
export const fitFontSize = (text: string, w: number, h: number, max = 160, min = 72, lh = 1.08) => {
  for (let s = max; s >= min; s -= 4) if (linesAt(text, s, w) * s * lh <= h) return s;
  return min;
};

const Box: React.FC<{ x: number; y: number; w: number; h: number; children: React.ReactNode }> = ({ x, y, w, h, children }) => (
  <div style={{ position: "absolute", left: x - w / 2, top: y - h / 2, width: w, height: h, display: "flex",
    alignItems: "center", justifyContent: "center" }}>{children}</div>
);

type Common = { x?: number; y?: number; w?: number; h?: number; max?: number; min?: number; color?: string;
  weight?: number; from?: number };

// One title or sentence that always fits. The default for any text.
export const FitText: React.FC<Common & { text: string }> = ({
  text, x = 540, y = 960, w = 940, h = 600, max = 160, min = 72, color = "#ffffff", weight = 900, from = 0 }) => {
  const f = useCurrentFrame();
  const p = prog(f, from, 14);
  const size = fitFontSize(text, w, h, max, min);
  return (
    <Box x={x} y={y} w={w} h={h}>
      <div style={{ fontSize: size, fontWeight: weight, color, lineHeight: 1.08, textAlign: "center",
        overflowWrap: "anywhere", opacity: Math.min(1, p * 3), transform: `translateY(${(1 - p) * 40}px)` }}>{text}</div>
    </Box>
  );
};

// Words pop in one by one. Words listed in `mark` get a marker highlight.
export const WordPop: React.FC<Common & { text: string; mark?: string[]; markColor?: string; markInk?: string;
  stagger?: number }> = ({
  text, mark = [], markColor = "#ffd400", markInk = "#111111", stagger = 5, x = 540, y = 960, w = 940, h = 600,
  max = 150, min = 72, color = "#ffffff", weight = 900, from = 0 }) => {
  const f = useCurrentFrame();
  const size = fitFontSize(text, w, h, max, min);
  const words = text.split(/\s+/).filter(Boolean);
  const keys = mark.map((m) => m.toLowerCase().replace(/[^a-z0-9$%]/g, ""));
  return (
    <Box x={x} y={y} w={w} h={h}>
      <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "center", columnGap: size * 0.28,
        rowGap: size * 0.08, fontSize: size, fontWeight: weight, lineHeight: 1.08 }}>
        {words.map((wd, i) => {
          const p = prog(f, from + i * stagger, 10);
          const marked = keys.includes(wd.toLowerCase().replace(/[^a-z0-9$%]/g, ""));
          const hl = marked ? prog(f, from + i * stagger + 6, 12) : 0;
          return (
            <span key={i} style={{ display: "inline-block", opacity: Math.min(1, p * 3), padding: "0 0.1em",
              transform: `translateY(${(1 - p) * 30}px) scale(${0.8 + 0.2 * p})`,
              backgroundImage: `linear-gradient(${markColor}, ${markColor})`, backgroundRepeat: "no-repeat",
              backgroundPosition: "0 0", backgroundSize: `${hl * 100}% 100%`,
              color: marked && hl > 0.5 ? markInk : color }}>{wd}</span>
          );
        })}
      </div>
    </Box>
  );
};

// Characters appear one after another with a cursor. For quotes, searches and typed facts.
export const Typewriter: React.FC<Common & { text: string; cps?: number }> = ({
  text, cps = 24, x = 540, y = 960, w = 940, h = 600, max = 120, min = 72, color = "#ffffff", weight = 700, from = 0 }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const size = fitFontSize(text, w, h, max, min);
  const n = Math.max(0, Math.min(text.length, Math.floor(((f - from) * cps) / fps)));
  const typing = n < text.length;
  const cursorOn = typing || Math.floor(f / 8) % 2 === 0;
  return (
    <Box x={x} y={y} w={w} h={h}>
      <div style={{ fontSize: size, fontWeight: weight, color, lineHeight: 1.1, textAlign: "left", overflowWrap: "anywhere",
        width: "100%" }}>
        <span>{text.slice(0, n)}</span>
        <span style={{ display: "inline-block", width: size * 0.08, height: size * 0.85, marginLeft: size * 0.04,
          verticalAlign: "-0.1em", backgroundColor: color, opacity: f >= from && cursorOn ? 1 : 0 }} />
        <span style={{ opacity: 0 }}>{text.slice(n)}</span>
      </div>
    </Box>
  );
};

// Each line slides up from behind a mask. For headlines and chapter titles.
export const MaskReveal: React.FC<Common & { lines: string[]; stagger?: number }> = ({
  lines, stagger = 6, x = 540, y = 960, w = 940, max = 150, min = 72, color = "#ffffff", weight = 900, from = 0 }) => {
  const f = useCurrentFrame();
  const longest = lines.reduce((a, b) => (b.length > a.length ? b : a), "");
  const size = fitFontSize(longest, w, 9999, max, min);
  const lineH = size * 1.15;
  return (
    <Box x={x} y={y} w={w} h={lineH * lines.length}>
      <div style={{ width: "100%", textAlign: "center", fontSize: size, fontWeight: weight, color }}>
        {lines.map((ln, i) => {
          const p = prog(f, from + i * stagger, 16);
          return (
            <div key={i} style={{ height: lineH, overflow: "hidden", lineHeight: `${lineH}px` }}>
              <div style={{ transform: `translateY(${(1 - p) * 110}%)` }}>{ln}</div>
            </div>
          );
        })}
      </div>
    </Box>
  );
};
