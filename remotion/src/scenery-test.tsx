import React from 'react';
import {AbsoluteFill, Composition, Sequence, registerRoot, useCurrentFrame} from 'remotion';
import {Forest, Meadow, Snowfall, Terrain} from './promptmode/kit';

const W = 1080;
const H = 1920;

const Snowy: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill>
      <Terrain kind="mountains" width={W} height={H} turn={f * 0.002} travel={f * 0.02} />
      <Forest kind="pine" width={W} height={H} baseY={1700} snow={0.9} mist="#dce8f2" />
      <Snowfall width={W} height={H} />
    </AbsoluteFill>
  );
};

const Green: React.FC = () => (
  <AbsoluteFill style={{background: 'linear-gradient(#79b4e6,#eef3e8)'}}>
    <Forest kind="leafy" width={W} height={H} baseY={1250} mist="#d9e6d8" />
    <Meadow width={W} height={H} baseY={1350} />
  </AbsoluteFill>
);

const Scene: React.FC = () => (
  <AbsoluteFill>
    <Sequence from={0} durationInFrames={75}><Snowy /></Sequence>
    <Sequence from={75} durationInFrames={75}><Green /></Sequence>
  </AbsoluteFill>
);

const Root: React.FC = () => (
  <Composition id="SceneryTest" component={Scene} durationInFrames={150} fps={30} width={W} height={H} />
);
registerRoot(Root);
