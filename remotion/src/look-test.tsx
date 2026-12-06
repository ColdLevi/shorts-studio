import React from 'react';
import {AbsoluteFill, Composition, Sequence, registerRoot, useCurrentFrame} from 'remotion';
import {Forest, Look, Meadow, Snowfall, Terrain, useLook} from './promptmode/kit';

const W = 1080;
const H = 1920;

const Peaks: React.FC = () => {
  const f = useCurrentFrame();
  const L = useLook();
  return <Terrain kind="mountains" width={W} height={H} travel={f * 0.02} sky={[L.skyTop, L.skyBottom]} sunColor={L.sun} />;
};

const Gorge: React.FC = () => {
  const f = useCurrentFrame();
  const L = useLook();
  return <Terrain kind="canyon" width={W} height={H} travel={f * 0.02} sky={[L.skyTop, L.skyBottom]} sunColor={L.sun} />;
};

const Woods: React.FC = () => {
  const L = useLook();
  return (
    <AbsoluteFill style={{background: `linear-gradient(${L.skyTop},${L.skyBottom})`}}>
      <Forest kind="pine" width={W} height={H} baseY={1500} snow={0.8} mist={L.fog} />
      <Snowfall width={W} height={H} />
    </AbsoluteFill>
  );
};

const Field: React.FC = () => {
  const L = useLook();
  return (
    <AbsoluteFill style={{background: `linear-gradient(${L.skyTop},${L.skyBottom})`}}>
      <Forest kind="leafy" width={W} height={H} baseY={1300} mist={L.fog} />
      <Meadow width={W} height={H} baseY={1400} />
    </AbsoluteFill>
  );
};

const Scene: React.FC = () => (
  <AbsoluteFill>
    <Sequence from={0} durationInFrames={60}><Look mood="golden"><Peaks /></Look></Sequence>
    <Sequence from={60} durationInFrames={60}><Look mood="dusk"><Gorge /></Look></Sequence>
    <Sequence from={120} durationInFrames={60}><Look mood="night"><Woods /></Look></Sequence>
    <Sequence from={180} durationInFrames={60}><Look mood="mist"><Field /></Look></Sequence>
  </AbsoluteFill>
);

registerRoot(() => (
  <Composition id="LookTest" component={Scene} durationInFrames={240} fps={30} width={W} height={H} />
));
