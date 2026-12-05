import React from 'react';
import {AbsoluteFill, Composition, registerRoot, useCurrentFrame, useVideoConfig} from 'remotion';
import {ThreeCanvas} from '@remotion/three';

const Scene: React.FC = () => {
  const f = useCurrentFrame();
  const {width, height} = useVideoConfig();
  return (
    <AbsoluteFill style={{backgroundColor: '#101018'}}>
      <ThreeCanvas width={width} height={height}>
        <ambientLight intensity={0.8} />
        <directionalLight position={[3, 4, 5]} intensity={2} />
        <mesh rotation={[f * 0.02, f * 0.03, 0]}>
          <boxGeometry args={[2, 2, 2]} />
          <meshStandardMaterial color="#ff8a3d" />
        </mesh>
      </ThreeCanvas>
    </AbsoluteFill>
  );
};

registerRoot(() => (
  <Composition id="ThreeTest" component={Scene} durationInFrames={90} fps={30} width={1080} height={1920} />
));
