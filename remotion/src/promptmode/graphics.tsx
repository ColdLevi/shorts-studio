// Shapes, icons and a green stage the bot can call by name. Everything animates from the frame.
import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame } from "remotion";
import { Circle, Ellipse, Heart, Pie, Polygon, Rect, Star, Triangle } from "@remotion/shapes";
import {
  ArrowRight, Bell, Brain, Camera, Check, Clock, Coins, Crown, DollarSign, Eye, Flame, Globe,
  Heart as HeartIcon, Lightbulb, Lock, Mic, Music, Play, Rocket, Shield, Skull,
  Star as StarIcon, Target, ThumbsUp, TrendingUp, Trophy, X, Zap,
} from "lucide-react";

export const GREEN = "#00b140";

export const ICONS = {
  "arrow-right": ArrowRight, bell: Bell, brain: Brain, camera: Camera, check: Check, clock: Clock,
  coins: Coins, crown: Crown, dollar: DollarSign, eye: Eye, flame: Flame, globe: Globe,
  heart: HeartIcon, lightbulb: Lightbulb, lock: Lock, mic: Mic, music: Music, play: Play,
  rocket: Rocket, shield: Shield, skull: Skull, star: StarIcon, target: Target, "thumbs-up": ThumbsUp,
  "trending-up": TrendingUp, trophy: Trophy, x: X, zap: Zap,
} as const;
export type IconName = keyof typeof ICONS;

export const SHAPE_KINDS = ["circle", "square", "rounded", "pill", "ellipse", "triangle", "hexagon",
  "star", "heart", "pie"] as const;
export type ShapeKind = (typeof SHAPE_KINDS)[number];

// 0 to 1 pop-in that starts at frame `from` and lasts `dur` frames.
const usePop = (from: number, dur: number) => {
  const f = useCurrentFrame();
  return interpolate(f, [from, from + dur], [0, 1], {
    extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.bezier(0.16, 1, 0.3, 1),
  });
};

// Centres a child at (x, y) on the 1080 by 1920 canvas, scaled and turned by the pop-in.
const Place: React.FC<{ x: number; y: number; size: number; rotate: number; from: number;
  children: React.ReactNode }> = ({ x, y, size, rotate, from, children }) => {
  const p = usePop(from, 14);
  return (
    <div style={{ position: "absolute", left: x - size / 2, top: y - size / 2, width: size, height: size,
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
  return <Place x={x} y={y} size={size} rotate={rotate} from={from}>{body}</Place>;
};

export const Icon: React.FC<{ name: IconName; x?: number; y?: number; size?: number; color?: string;
  weight?: number; rotate?: number; from?: number }> = ({
  name, x = 540, y = 960, size = 240, color = "#ffffff", weight = 2.5, rotate = 0, from = 0 }) => {
  const Glyph = ICONS[name];
  return (
    <Place x={x} y={y} size={size} rotate={rotate} from={from}>
      <Glyph size={size} color={color} strokeWidth={weight} />
    </Place>
  );
};

// An icon sitting on a filled circle. The most common sticker in short videos.
export const IconBadge: React.FC<{ name: IconName; x?: number; y?: number; size?: number;
  fill?: string; color?: string; from?: number }> = ({
  name, x = 540, y = 960, size = 300, fill = "#ffd400", color = "#111111", from = 0 }) => (
  <>
    <Shape kind="circle" x={x} y={y} size={size} color={fill} from={from} />
    <Icon name={name} x={x} y={y} size={size * 0.52} color={color} from={from + 3} />
  </>
);

// Flat chroma-green backdrop. Put objects on it, then key the green out when the clip is overlaid.
export const GreenStage: React.FC<{ children?: React.ReactNode; color?: string }> = ({
  children, color = GREEN }) => (
  <AbsoluteFill style={{ backgroundColor: color }}>{children}</AbsoluteFill>
);
