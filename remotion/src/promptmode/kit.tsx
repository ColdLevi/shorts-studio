// Prebuilt, polished pieces for prompt-mode videos. Import from "./kit" inside Video.tsx.
import React from "react";
import { globeSvg } from "./globe";

export type GlobeProps = {
  size?: number;                 // diameter of the planet in px (default 900)
  lon?: number;                  // longitude facing the camera; animate it to spin the globe, e.g. -40 + frame * 0.5
  lat?: number;                  // tilt, default 18
  cut?: number;                  // 0 = whole planet, 1 = wedge fully open showing crust, mantle, outer core, inner core
  cutAngle?: number;             // wedge direction in degrees (0 = right, 90 = up), default 35
  clouds?: boolean;              // default true
  zoom?: number;                 // scale about the planet centre; 1 = normal, 5 or more dives into the core when cut is open
  id?: string;                   // unique prefix if two globes appear in the same frame
  style?: React.CSSProperties;   // position it yourself, e.g. { position: "absolute", left: 90, top: 400 }
};

// A real-looking Earth: shaded ocean, continents, deserts, forests, ice caps, drifting clouds, atmosphere glow.
export const Globe: React.FC<GlobeProps> = ({ size = 900, lon = 0, lat = 18, cut = 0, cutAngle = 35, clouds = true, zoom = 1, id = "gl", style }) => {
  const svg = globeSvg({ lon, lat, cut, cutAngle, clouds, id });
  return (
    <div style={{ width: size, height: size, position: "relative", transform: `scale(${zoom})`, transformOrigin: "50% 50%", ...style }}>
      <div
        style={{ position: "absolute", left: -size * 0.15, top: -size * 0.15, width: size * 1.3, height: size * 1.3 }}
        dangerouslySetInnerHTML={{ __html: svg }}
      />
    </div>
  );
};

export { Terrain } from "./terrain";
export { OccluderWipe, PullBack, CrtScreen } from "./film";
export { NatureOccluder } from "./occluder";
export { Snowfall, Forest, Meadow } from "./scenery";

export { IrisWipe, WhipPan, FlashCut, ZoomThrough, GlitchCut } from "./cuts";
export { DepthPhoto } from "./depthphoto";

export { Shape, Icon, IconBadge, TextBubble, Burst, StatPop, GreenStage, GREEN, SHAPE_KINDS } from "./graphics";

export { FitText, WordPop, Typewriter, MaskReveal, fitFontSize } from "./text";

export { Captions } from "./captions";

export * from "./sketch";
