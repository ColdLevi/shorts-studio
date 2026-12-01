import React from 'react';
import { createRoot } from 'react-dom/client';
import { flushSync } from 'react-dom';
import { Config, Frame } from './shim';
import { LayerStack } from '../../remotion/src/studio/Layers';
import { layout } from '../../remotion/src/studio/layout';

const w = window as any;
const d = w.__layerData;
const keep = Object.values(d.assets as Record<string, string>).map((s) => { const i = new Image(); i.src = s; return i; });
const config = { width: d.width, height: d.height, fps: d.fps, durationInFrames: Math.ceil(d.total * d.fps) };
const root = createRoot(document.getElementById('layers')!);
// One constant element: only components that read the frame re-render, as in Remotion.
const tree = <LayerStack {...d.props} L={layout(d.width, d.height)} />;
const draw = (t: number) => {
  const f = Math.max(0, Math.floor(t * d.fps + 1e-4));
  flushSync(() => root.render(<Config.Provider value={config}><Frame.Provider value={f}>{tree}</Frame.Provider></Config.Provider>));
};
w.__hfLayers = draw;
w.__layerImages = keep;
w.__hfThreeRender = w.__hfThreeRender || [];
w.__hfThreeRender.push(draw);
window.addEventListener('hf-seek', (e: any) => draw(e.detail.time));
draw(w.__hfThreeTime || 0);
