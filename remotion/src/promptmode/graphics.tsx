// Shapes, icons, recipes and a green stage the bot can call by name. Everything animates from the frame.
import React from "react";
import { AbsoluteFill, Easing, interpolate, random, useCurrentFrame } from "remotion";
import { Circle, Ellipse, Heart, Pie, Polygon, Rect, Star, Triangle } from "@remotion/shapes";
import { icons } from "lucide-react";

export const GREEN = "#00b140";

export const SHAPE_KINDS = ["circle", "square", "rounded", "pill", "ellipse", "triangle", "hexagon",
  "star", "heart", "pie"] as const;
export type ShapeKind = (typeof SHAPE_KINDS)[number];

// Short names the bot may use besides any lucide name in kebab-case ("trending-up", "thumbs-up").
const ALIAS: Record<string, string> = { dollar: "DollarSign", money: "Banknote", fire: "Flame",
  idea: "Lightbulb", like: "ThumbsUp", win: "Trophy", time: "Clock", world: "Globe" };

const pascal = (s: string) => s.split(/[-_ ]+/).filter(Boolean)
  .map((w) => w.charAt(0).toUpperCase() + w.slice(1)).join("");

const lev = (a: string, b: string) => {
  const row = Array.from({ length: b.length + 1 }, (_, j) => j);
  for (let i = 1; i <= a.length; i++) {
    let prev = row[0];
    row[0] = i;
    for (let j = 1; j <= b.length; j++) {
      const keep = row[j];
      row[j] = Math.min(row[j] + 1, row[j - 1] + 1, prev + (a[i - 1] === b[j - 1] ? 0 : 1));
      prev = keep;
    }
  }
  return row[b.length];
};

type Glyph = React.ComponentType<{ size?: number; color?: string; strokeWidth?: number }>;

// Finds any lucide icon. A wrong name stops the render and names the closest real ones.
const resolveIcon = (name: string): Glyph => {
  const table = icons as unknown as Record<string, Glyph>;
  const key = ALIAS[name.toLowerCase()] ?? pascal(name);
  if (table[key]) return table[key];
  const near = Object.keys(table)
    .map((n) => [n, lev(n.toLowerCase(), key.toLowerCase())] as const)
    .sort((a, b) => a[1] - b[1]).slice(0, 4).map((n) => n[0]).join(", ");
  throw new Error(`Unknown icon "${name}". Closest real names: ${near}`);
};

// 0 to 1 pop-in that starts at frame `from` and lasts `dur` frames.
const usePop = (from: number, dur = 14) => {
  const f = useCurrentFrame();
  return interpolate(f, [from, from + dur], [0, 1], {
    extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.bezier(0.16, 1, 0.3, 1),
  });
};

// Centres a child at (x, y) on the 1080 by 1920 canvas, scaled and turned by the pop-in.
const Place: React.FC<{ x: number; y: number; w: number; h: number; rotate: number; from: number;
  children: React.ReactNode }> = ({ x, y, w, h, rotate, from, children }) => {
  const p = usePop(from);
  return (
    <div style={{ position: "absolute", left: x - w / 2, top: y - h / 2, width: w, height: h,
      display: "flex", alignItems: "center", justifyContent: "center", opacity: Math.min(1, p * 3),
      scale: String(p), rotate: `${rotate * p}deg` }}>
      {children}
    </div>
  );
};

export const Shape: React.FC<{ kind: ShapeKind; x?: number; y?: number; size?: number; color?: string;
  outline?: string; rotate?: number; from?: number; progress?: number }> = ({
  kind, x = 540, y = 960, size = 300, color = "#ffffff", outline, rotate = 0, from = 0, progress = 0.75 }) => {
  const line = outline ? { stroke: outline, strokeWidth: Math.max(6, size / 30) } : {};
  const r = size / 2;
  let body: React.ReactNode;
  if (kind === "circle") body = <Circle radius={r} fill={color} {...line} />;
  else if (kind === "square") body = <Rect width={size} height={size} fill={color} {...line} />;
  else if (kind === "rounded") body = <Rect width={size} height={size} cornerRadius={size * 0.22} fill={color} {...line} />;
  else if (kind === "pill") body = <Rect width={size} height={size * 0.5} cornerRadius={size * 0.25} fill={color} {...line} />;
  else if (kind === "ellipse") body = <Ellipse rx={r} ry={r * 0.62} fill={color} {...line} />;
  else if (kind === "triangle") body = <Triangle length={size} direction="up" fill={color} {...line} />;
  else if (kind === "hexagon") body = <Polygon points={6} radius={r} fill={color} {...line} />;
  else if (kind === "star") body = <Star points={5} innerRadius={r * 0.48} outerRadius={r} fill={color} {...line} />;
  else if (kind === "heart") body = <Heart size={size} fill={color} {...line} />;
  else body = <Pie radius={r} progress={progress} fill={color} {...line} />;
  return <Place x={x} y={y} w={size} h={size} rotate={rotate} from={from}>{body}</Place>;
};

export const Icon: React.FC<{ name: string; x?: number; y?: number; size?: number; color?: string;
  weight?: number; rotate?: number; from?: number }> = ({
  name, x = 540, y = 960, size = 240, color = "#ffffff", weight = 2.5, rotate = 0, from = 0 }) => {
  const G = resolveIcon(name);
  return (
    <Place x={x} y={y} w={size} h={size} rotate={rotate} from={from}>
      <G size={size} color={color} strokeWidth={weight} />
    </Place>
  );
};

// An icon sitting on a filled circle. The most common sticker in short videos.
export const IconBadge: React.FC<{ name: string; x?: number; y?: number; size?: number;
  fill?: string; color?: string; from?: number }> = ({
  name, x = 540, y = 960, size = 300, fill = "#ffd400", color = "#111111", from = 0 }) => (
  <>
    <Shape kind="circle" x={x} y={y} size={size} color={fill} from={from} />
    <Icon name={name} x={x} y={y} size={size * 0.52} color={color} from={from + 3} />
  </>
);

// Speech bubble with a tail. Text is 84px or more so it reads on a phone.
export const TextBubble: React.FC<{ text: string; x?: number; y?: number; width?: number; fill?: string;
  color?: string; tail?: "left" | "right"; from?: number }> = ({
  text, x = 540, y = 960, width = 820, fill = "#ffffff", color = "#111111", tail = "left", from = 0 }) => {
  const height = 300;
  const p = usePop(from);
  return (
    <div style={{ position: "absolute", left: x - width / 2, top: y - height / 2, width, height: height + 80,
      scale: String(p), opacity: Math.min(1, p * 3), transformOrigin: tail === "left" ? "15% 100%" : "85% 100%" }}>
      <div style={{ width, height, borderRadius: 70, backgroundColor: fill, display: "flex",
        alignItems: "center", justifyContent: "center", padding: 40, boxSizing: "border-box",
        color, fontSize: 96, fontWeight: 900, textAlign: "center", lineHeight: 1.05 }}>{text}</div>
      <div style={{ position: "absolute", top: height - 6, [tail === "left" ? "left" : "right"]: 110,
        width: 0, height: 0, borderLeft: "40px solid transparent", borderRight: "40px solid transparent",
        borderTop: `80px solid ${fill}`, transform: tail === "left" ? "none" : "scaleX(-1)" }} />
    </div>
  );
};

// Pieces fly out from a point and settle. Same seed gives the same burst every render.
export const Burst: React.FC<{ x?: number; y?: number; count?: number; reach?: number; colors?: string[];
  kinds?: ShapeKind[]; from?: number; seed?: string }> = ({
  x = 540, y = 960, count = 14, reach = 460, colors = ["#ffd400", "#ff4d6d", "#ffffff", "#7c4dff"],
  kinds = ["star", "circle", "triangle", "heart"], from = 0, seed = "burst" }) => {
  const f = useCurrentFrame();
  const t = interpolate(f, [from, from + 22], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp",
    easing: Easing.bezier(0.16, 1, 0.3, 1) });
  return (
    <>
      {Array.from({ length: count }, (_, i) => {
        const a = ((i + random(seed + "a" + i) * 0.6) / count) * Math.PI * 2;
        const d = reach * (0.55 + random(seed + "d" + i) * 0.45) * t;
        return <Shape key={i} kind={kinds[i % kinds.length]} x={x + Math.cos(a) * d} y={y + Math.sin(a) * d}
          size={70 + random(seed + "s" + i) * 70} color={colors[i % colors.length]}
          rotate={(random(seed + "r" + i) - 0.5) * 120} from={from} />;
      })}
    </>
  );
};

// Big number that counts up, with an icon badge above it.
export const StatPop: React.FC<{ value: number; label: string; icon?: string; prefix?: string;
  suffix?: string; x?: number; y?: number; color?: string; accent?: string; from?: number }> = ({
  value, label, icon = "trending-up", prefix = "", suffix = "", x = 540, y = 960, color = "#ffffff",
  accent = "#ffd400", from = 0 }) => {
  const f = useCurrentFrame();
  const shown = Math.round(interpolate(f, [from + 6, from + 36], [0, value], {
    extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.bezier(0.16, 1, 0.3, 1) }));
  const p = usePop(from);
  return (
    <>
      <IconBadge name={icon} x={x} y={y - 330} size={260} fill={accent} from={from} />
      <div style={{ position: "absolute", left: 0, width: 1080, top: y - 130, textAlign: "center", color,
        fontSize: 300, fontWeight: 900, letterSpacing: -10, lineHeight: 1, scale: String(0.8 + 0.2 * p),
        opacity: Math.min(1, p * 3) }}>{prefix}{shown.toLocaleString("en-US")}{suffix}</div>
      <div style={{ position: "absolute", left: 60, width: 960, top: y + 220, textAlign: "center", color,
        fontSize: 84, fontWeight: 700, opacity: Math.min(1, p * 3) }}>{label}</div>
    </>
  );
};

// Flat chroma-green backdrop. Put objects on it, then key the green out when the clip is overlaid.
export const GreenStage: React.FC<{ children?: React.ReactNode; color?: string }> = ({
  children, color = GREEN }) => (
  <AbsoluteFill style={{ backgroundColor: color }}>{children}</AbsoluteFill>
);
