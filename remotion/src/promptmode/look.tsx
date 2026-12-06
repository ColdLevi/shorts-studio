import React, { createContext, useContext } from "react";
import { useCurrentFrame } from "remotion";

export type Mood = "dawn" | "day" | "golden" | "dusk" | "night" | "overcast" | "mist";

export type LookPalette = {
  skyTop: string; skyBottom: string;  // sky gradient, also for Terrain sky={[skyTop, skyBottom]}
  sun: string;                        // light colour
  fog: string;                        // haze colour in the distance
  shadow: string;                     // shaded areas, dark ink
  accent: string;                     // one highlight colour
};

type Spec = LookPalette & {
  filter: string;                     // CSS grade on everything underneath
  tint: string; tintOpacity: number;  // soft colour wash
  glowAt: [number, number];           // light source, 0 to 1 across and down
  glow: number; haze: number; vignette: number; grain: number;
};

const SPECS: Record<Mood, Spec> = {
  dawn:     { skyTop: "#4b5f8f", skyBottom: "#f2b8a0", sun: "#ffd9b0", fog: "#e8c9c4", shadow: "#2b3350", accent: "#ff9f7a",
              filter: "contrast(1.06) saturate(1.05) brightness(1.02)", tint: "#ff9f7a", tintOpacity: 0.3, glowAt: [0.2, 0.62], glow: 0.35, haze: 0.14, vignette: 0.35, grain: 0.07 },
  day:      { skyTop: "#3d8fe0", skyBottom: "#cfe6f5", sun: "#fff4d6", fog: "#d5e6f0", shadow: "#27405a", accent: "#ffd34e",
              filter: "contrast(1.08) saturate(1.12) brightness(1.03)", tint: "#fff1c9", tintOpacity: 0.1, glowAt: [0.75, 0.15], glow: 0.18, haze: 0.1, vignette: 0.25, grain: 0.05 },
  golden:   { skyTop: "#5a78b8", skyBottom: "#f6c27a", sun: "#ffcf7a", fog: "#efc99a", shadow: "#3a2a2a", accent: "#ff8a3d",
              filter: "contrast(1.1) saturate(1.1) brightness(1.02) sepia(0.18)", tint: "#ffa83d", tintOpacity: 0.32, glowAt: [0.78, 0.5], glow: 0.45, haze: 0.14, vignette: 0.4, grain: 0.07 },
  dusk:     { skyTop: "#2b2f6b", skyBottom: "#e1807a", sun: "#ff9a7a", fog: "#b98aa0", shadow: "#171a3a", accent: "#ffb36b",
              filter: "contrast(1.12) saturate(1.05) brightness(0.88)", tint: "#8a4a9a", tintOpacity: 0.34, glowAt: [0.3, 0.6], glow: 0.35, haze: 0.16, vignette: 0.45, grain: 0.08 },
  night:    { skyTop: "#050818", skyBottom: "#1c2a55", sun: "#a9c4ff", fog: "#1f2d52", shadow: "#03050f", accent: "#7fd1ff",
              filter: "contrast(1.12) saturate(0.95) brightness(0.78)", tint: "#2a3f8f", tintOpacity: 0.4, glowAt: [0.7, 0.2], glow: 0.3, haze: 0.14, vignette: 0.5, grain: 0.1 },
  overcast: { skyTop: "#8a98a8", skyBottom: "#d4dbe0", sun: "#eef2f5", fog: "#cfd7dc", shadow: "#2c353e", accent: "#8fb3c9",
              filter: "contrast(1.04) saturate(0.88) brightness(1.02)", tint: "#b9c5cf", tintOpacity: 0.3, glowAt: [0.5, 0.1], glow: 0.08, haze: 0.2, vignette: 0.3, grain: 0.06 },
  mist:     { skyTop: "#7f9bb0", skyBottom: "#e3ecef", sun: "#ffffff", fog: "#dfe9ec", shadow: "#2d4250", accent: "#9fd0c8",
              filter: "contrast(1.02) saturate(0.92) brightness(1.04)", tint: "#eef6f6", tintOpacity: 0.3, glowAt: [0.6, 0.3], glow: 0.14, haze: 0.3, vignette: 0.28, grain: 0.05 },
};

const LookContext = createContext<LookPalette>(SPECS.day);

// Colours of the video's look. Call it inside a scene, under <Look>.
export const useLook = (): LookPalette => useContext(LookContext);

export type LookProps = {
  mood?: Mood;          // one mood for the whole video
  grain?: number;       // film grain 0 to 0.2, default from the mood
  vignette?: number;    // dark edges 0 to 0.8
  glow?: number;        // light bloom around the light source 0 to 0.8
  haze?: number;        // distance haze 0 to 0.5
  children?: React.ReactNode;
};

const fill: React.CSSProperties = { position: "absolute", left: 0, top: 0, right: 0, bottom: 0, pointerEvents: "none" };

// One colour grade, light, haze, vignette and grain over everything inside it.
// Wrap the whole video in ONE <Look>, outside any TransitionSeries.
export const Look: React.FC<LookProps> = ({ mood = "day", grain, vignette, glow, haze, children }) => {
  const f = useCurrentFrame();
  const s = SPECS[mood] ?? SPECS.day;
  const g = grain ?? s.grain, v = vignette ?? s.vignette, gl = glow ?? s.glow, hz = haze ?? s.haze;
  const seed = Math.floor(f / 2) % 97;
  return (
    <LookContext.Provider value={s}>
      <div style={{ ...fill, pointerEvents: "auto", overflow: "hidden", filter: s.filter }}>{children}</div>
      <div style={{ ...fill, background: s.tint, opacity: s.tintOpacity, mixBlendMode: "soft-light" }} />
      <div style={{ ...fill, background: s.tint, opacity: s.tintOpacity * 0.55, mixBlendMode: "color" }} />
      <div style={{ ...fill, background: `linear-gradient(to top, ${s.fog} 0%, transparent 42%)`, opacity: hz }} />
      <div style={{ ...fill, background: `radial-gradient(circle at ${s.glowAt[0] * 100}% ${s.glowAt[1] * 100}%, ${s.sun} 0%, transparent 55%)`, opacity: gl, mixBlendMode: "screen" }} />
      <div style={{ ...fill, background: `radial-gradient(ellipse at 50% 50%, transparent 52%, #000 135%)`, opacity: v }} />
      <svg style={{ ...fill, width: "100%", height: "100%", opacity: g, mixBlendMode: "overlay" }} viewBox="0 0 540 960" preserveAspectRatio="none">
        <filter id="lookgrain" x="0" y="0" width="100%" height="100%">
          <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed={seed} stitchTiles="stitch" />
          <feColorMatrix type="saturate" values="0" />
        </filter>
        <rect width="540" height="960" filter="url(#lookgrain)" />
      </svg>
    </LookContext.Provider>
  );
};
