import React from 'react';
import {AbsoluteFill, Composition, registerRoot, useCurrentFrame} from 'remotion';
import {TransitionSeries, linearTiming} from '@remotion/transitions';
import {slide} from '@remotion/transitions/slide';
import {noise2D} from '@remotion/noise';
import {evolvePath} from '@remotion/paths';
import {Star} from '@remotion/shapes';

const A: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{background: '#101828', alignItems: 'center', justifyContent: 'center'}}>
      <div style={{transform: `translateY(${noise2D('a', f / 30, 0) * 80}px)`}}>
        <Star points={5} innerRadius={120} outerRadius={280} fill="#ffb347" />
      </div>
    </AbsoluteFill>
  );
};

const B: React.FC = () => {
  const f = useCurrentFrame();
  const d = 'M 100 960 C 350 500 730 1420 980 960';
  const line = evolvePath(Math.min(1, f / 45), d);
  return (
    <AbsoluteFill style={{background: '#f4efe6'}}>
      <svg width={1080} height={1920}>
        <path d={d} fill="none" stroke="#101828" strokeWidth={24} {...line} />
      </svg>
    </AbsoluteFill>
  );
};

const Scene: React.FC = () => (
  <TransitionSeries>
    <TransitionSeries.Sequence durationInFrames={75}><A /></TransitionSeries.Sequence>
    <TransitionSeries.Transition presentation={slide()} timing={linearTiming({durationInFrames: 15})} />
    <TransitionSeries.Sequence durationInFrames={60}><B /></TransitionSeries.Sequence>
  </TransitionSeries>
);

registerRoot(() => (
  <Composition id="AddonsTest" component={Scene} durationInFrames={120} fps={30} width={1080} height={1920} />
));
// rerun
