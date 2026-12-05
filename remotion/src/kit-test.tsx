import React from 'react';
import {AbsoluteFill, Composition, Sequence, interpolate, registerRoot, useCurrentFrame} from 'remotion';
import {CrtScreen, PillarWipe, PullBack, Terrain} from './promptmode/kit';

const W = 1080;
const H = 1920;

const Land: React.FC<{kind: 'mountains' | 'canyon'}> = ({kind}) => {
  const f = useCurrentFrame();
  return <Terrain kind={kind} width={W} height={H} turn={f * 0.002} travel={f * 0.02} />;
};

const Cut: React.FC = () => {
  const f = useCurrentFrame();
  return <PillarWipe progress={interpolate(f, [5, 40], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})}
    from={<Land kind="mountains" />} to={<Land kind="canyon" />} />;
};

const Back: React.FC = () => {
  const f = useCurrentFrame();
  return <PullBack progress={interpolate(f, [5, 55], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})}
    inner={<Land kind="canyon" />} world={<AbsoluteFill style={{background: '#3b2f2a'}} />} />;
};

const Scene: React.FC = () => (
  <AbsoluteFill>
    <Sequence durationInFrames={60}><Land kind="mountains" /></Sequence>
    <Sequence from={60} durationInFrames={60}><Land kind="canyon" /></Sequence>
    <Sequence from={120} durationInFrames={45}><Cut /></Sequence>
    <Sequence from={165} durationInFrames={60}><Back /></Sequence>
    <Sequence from={225} durationInFrames={45}><CrtScreen><Land kind="mountains" /></CrtScreen></Sequence>
  </AbsoluteFill>
);

registerRoot(() => (
  <Composition id="KitTest" component={Scene} durationInFrames={270} fps={30} width={W} height={H} />
));
// rerun
