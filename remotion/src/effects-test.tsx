import React from 'react';
import {AbsoluteFill, Composition, HtmlInCanvas, interpolate, registerRoot, useCurrentFrame} from 'remotion';
import {glow} from '@remotion/effects/glow';
import {vignette} from '@remotion/effects/vignette';
import {colorCorrection} from '@remotion/effects/color-correction';
import {Terrain} from './promptmode/kit';

const W = 1080;
const H = 1920;

const Sun: React.FC = () => {
  const f = useCurrentFrame();
  const y = interpolate(f, [0, 90], [1100, 700], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{background: 'linear-gradient(#10203f,#d98a4a)'}}>
      <div style={{position: 'absolute', left: 340, top: y, width: 400, height: 400, borderRadius: '50%', background: '#ffe9a8'}} />
    </AbsoluteFill>
  );
};

const Scene: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill>
      <HtmlInCanvas width={W} height={H} effects={[glow({}), colorCorrection({contrast: 1.1, saturation: 1.15}), vignette({})]}>
        <Sun />
      </HtmlInCanvas>
      <div style={{position: 'absolute', left: 40, top: 40, width: 300, height: 200, overflow: 'hidden'}}>
        <Terrain kind="mountains" width={W} height={H} travel={f * 0.02} />
      </div>
    </AbsoluteFill>
  );
};

registerRoot(() => (
  <Composition id="EffectsTest" component={Scene} durationInFrames={90} fps={30} width={W} height={H} />
));
