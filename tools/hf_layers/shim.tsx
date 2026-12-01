// Stands in for 'remotion' so the real Studio layers can run inside a HyperFrames page.
import React, { createContext, useContext } from 'react';
export { interpolate, spring, Easing } from 'remotion-real';
export const Frame = createContext(0);
export const Config = createContext({ width: 1080, height: 1920, fps: 30, durationInFrames: 1 });
export const useCurrentFrame = () => useContext(Frame);
export const useVideoConfig = () => useContext(Config);
export const AbsoluteFill: React.FC<React.HTMLAttributes<HTMLDivElement>> = ({ style, ...p }) => (
  <div {...p} style={{ position: 'absolute', top: 0, left: 0, right: 0, bottom: 0, width: '100%', height: '100%', display: 'flex', flexDirection: 'column', ...style }} />
);
export const Sequence: React.FC<{ from?: number; durationInFrames?: number; children?: React.ReactNode }> = ({ from = 0, durationInFrames = Infinity, children }) => {
  const f = useContext(Frame) - from;
  const c = useContext(Config);
  if (f < 0 || f >= durationInFrames) return null;
  return (
    <Config.Provider value={{ ...c, durationInFrames }}>
      <Frame.Provider value={f}><AbsoluteFill>{children}</AbsoluteFill></Frame.Provider>
    </Config.Provider>
  );
};
export const Img: React.FC<React.ImgHTMLAttributes<HTMLImageElement>> = (p) => <img decoding="sync" {...p} />;
export const OffthreadVideo: React.FC<Record<string, unknown>> = () => null;
export const staticFile = (s: string) => s;
