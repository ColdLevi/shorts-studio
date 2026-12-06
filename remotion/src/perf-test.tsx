import React from 'react';
import {AbsoluteFill, Composition, registerRoot, useCurrentFrame} from 'remotion';
import {linearTiming, TransitionSeries} from '@remotion/transitions';
import {fade} from '@remotion/transitions/fade';
import {Forest, Meadow, Snowfall, Terrain} from './promptmode/kit';

const W = 1080;
const H = 1920;

const Peaks: React.FC<{seed: string}> = ({seed}) => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill>
      <Terrain kind="mountains" width={W} height={H} travel={f * 0.02} seed={seed} />
      <Forest kind="pine" width={W} height={H} baseY={1700} snow={0.8} />
      <Snowfall width={W} height={H} />
    </AbsoluteFill>
  );
};

const Gorge: React.FC<{seed: string}> = ({seed}) => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill>
      <Terrain kind="canyon" width={W} height={H} travel={f * 0.02} seed={seed} />
      <Meadow width={W} height={H} baseY={1600} />
    </AbsoluteFill>
  );
};

// Five heavy scenes, like a real chapter: 3D terrain in every scene plus plants and snow, joined by fades.
const Scene: React.FC = () => (
  <TransitionSeries>
    <TransitionSeries.Sequence durationInFrames={72}><Peaks seed="a" /></TransitionSeries.Sequence>
    <TransitionSeries.Transition presentation={fade()} timing={linearTiming({durationInFrames: 12})} />
    <TransitionSeries.Sequence durationInFrames={72}><Gorge seed="b" /></TransitionSeries.Sequence>
    <TransitionSeries.Transition presentation={fade()} timing={linearTiming({durationInFrames: 12})} />
    <TransitionSeries.Sequence durationInFrames={72}><Peaks seed="c" /></TransitionSeries.Sequence>
    <TransitionSeries.Transition presentation={fade()} timing={linearTiming({durationInFrames: 12})} />
    <TransitionSeries.Sequence durationInFrames={72}><Gorge seed="d" /></TransitionSeries.Sequence>
    <TransitionSeries.Transition presentation={fade()} timing={linearTiming({durationInFrames: 12})} />
    <TransitionSeries.Sequence durationInFrames={72}><Peaks seed="e" /></TransitionSeries.Sequence>
  </TransitionSeries>
);

registerRoot(() => (
  <Composition id="PerfTest" component={Scene} durationInFrames={72 * 5 - 12 * 4} fps={30} width={W} height={H} />
));
