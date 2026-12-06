import React from 'react';
import {AbsoluteFill, Composition, Sequence, registerRoot} from 'remotion';
import {DepthPhoto, Look} from './promptmode/kit';

const W = 1080;
const H = 1920;

const Scene: React.FC = () => (
  <Look mood="golden">
    <AbsoluteFill style={{background: '#000'}}>
      <Sequence from={0} durationInFrames={90}><DepthPhoto id="canyon" move="push" /></Sequence>
      <Sequence from={90} durationInFrames={90}><DepthPhoto id="river" move="left" /></Sequence>
    </AbsoluteFill>
  </Look>
);

registerRoot(() => (
  <Composition id="DepthTest" component={Scene} durationInFrames={180} fps={30} width={W} height={H} />
));
