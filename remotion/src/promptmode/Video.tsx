import React from "react";
import { AbsoluteFill } from "remotion";

type Scene = { start: number; dur: number; speakFrom: number; speakFor: number };

// Placeholder. tools/promptmode/run.py replaces this file with the model's code at run time.
export const Video: React.FC<{ scenes: Scene[] }> = ({ scenes }) => (
  <AbsoluteFill style={{ background: "#111", color: "#eee", alignItems: "center", justifyContent: "center", fontSize: 64 }}>
    prompt mode placeholder ({scenes.length} scenes)
  </AbsoluteFill>
);
