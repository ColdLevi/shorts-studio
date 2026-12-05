// Things from the world that can pass close to the camera and carry a cut.
import React from "react";
import { random } from "remotion";

export type OccluderKind = "rock" | "cloud" | "tree";

const jag = (seed: string, side: number, base: number, amount: number) =>
  Array.from({ length: 25 }, (_, i) => [base + side * random(`${seed}${side}${i}`) * amount, (i / 24) * 200]);

const Column: React.FC<{ seed: string; inset: number; rough: number; colours: [string, string, string];
  streaks: string; vertical?: boolean }> = ({ seed, inset, rough, colours, streaks, vertical }) => {
  const left = jag(seed, 1, inset, rough);
  const right = jag(seed, -1, 100 - inset, rough).reverse();
  const outline = [...left, ...right].map(([x, y]) => `${x},${y}`).join(" ");
  const id = `occ-${seed}`;
  return (
    <svg width="100%" height="100%" viewBox="0 0 100 200" preserveAspectRatio="none" style={{ overflow: "visible" }}>
      <defs>
        <linearGradient id={id} x1="0" x2="1" y1="0" y2="0">
          <stop offset="0" stopColor={colours[0]} />
          <stop offset="0.38" stopColor={colours[1]} />
          <stop offset="1" stopColor={colours[2]} />
        </linearGradient>
        <clipPath id={id + "c"}><polygon points={outline} /></clipPath>
      </defs>
      <polygon points={outline} fill={`url(#${id})`} />
      <g clipPath={`url(#${id}c)`}>
        {Array.from({ length: 70 }, (_, i) => {
          const x = random(seed + "x" + i) * 100, y = random(seed + "y" + i) * 200;
          const long = 8 + random(seed + "l" + i) * (vertical ? 40 : 45);
          const d = vertical ? `M ${x} ${y} q 2 ${long / 2} -1 ${long}` : `M ${x - long / 2} ${y} q ${long / 2} 4 ${long} -1`;
          return <path key={i} d={d} fill="none" stroke={i % 3 === 0 ? "#ffffff" : streaks}
            strokeOpacity={i % 3 === 0 ? 0.12 : 0.45} strokeWidth={0.5 + random(seed + "w" + i) * 2} />;
        })}
      </g>
    </svg>
  );
};

const Cloud: React.FC<{ seed: string }> = ({ seed }) => (
  <svg width="100%" height="100%" viewBox="0 0 100 200" preserveAspectRatio="none" style={{ overflow: "visible" }}>
    <defs>
      <filter id={`soft-${seed}`} x="-60%" y="-20%" width="220%" height="140%">
        <feGaussianBlur stdDeviation="5" />
      </filter>
    </defs>
    <g filter={`url(#soft-${seed})`}>
      <rect x="22" y="-20" width="56" height="240" fill="#e9edf2" />
      {Array.from({ length: 46 }, (_, i) => (
        <ellipse key={i} cx={14 + random(seed + "x" + i) * 72} cy={random(seed + "y" + i) * 210 - 5}
          rx={12 + random(seed + "r" + i) * 16} ry={9 + random(seed + "s" + i) * 14}
          fill={["#ffffff", "#e9edf2", "#d3dae3"][i % 3]} />
      ))}
    </g>
  </svg>
);

export const NatureOccluder: React.FC<{ kind: OccluderKind; seed?: string }> = ({ kind, seed = "a" }) => {
  if (kind === "cloud") return <Cloud seed={seed} />;
  if (kind === "tree") return <Column seed={seed + "tree"} inset={24} rough={7} vertical
    colours={["#1c120b", "#6b4a31", "#241710"]} streaks="#140c07" />;
  return <Column seed={seed + "rock"} inset={4} rough={22}
    colours={["#2a140d", "#a8552f", "#3a1d12"]} streaks="#2a120a" />;
};
