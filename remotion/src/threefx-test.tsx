import React from 'react';
import {AbsoluteFill, Composition, registerRoot, useCurrentFrame, useVideoConfig} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {Sky} from '@react-three/drei';
import {Bloom, EffectComposer, Noise, Vignette} from '@react-three/postprocessing';

const W = 1080;
const H = 1920;

const World: React.FC = () => {
  const f = useCurrentFrame();
  const {width, height} = useVideoConfig();
  return (
    <ThreeCanvas width={width} height={height} camera={{position: [0, 1.2, 7], fov: 50}}>
      <Sky sunPosition={[0, 0.08 + f * 0.001, -1]} turbidity={6} rayleigh={2} />
      <ambientLight intensity={0.4} />
      <directionalLight position={[5, 5, 5]} intensity={0.8} />
      <mesh position={[0, 0.2 + Math.sin(f * 0.1) * 0.2, 0]} rotation={[0, f * 0.03, 0]}>
        <icosahedronGeometry args={[1.2, 1]} />
        <meshStandardMaterial color="#222" emissive="#ff7a3c" emissiveIntensity={2.5} />
      </mesh>
      <mesh position={[0, -1.6, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[40, 40]} />
        <meshStandardMaterial color="#2a3a2a" />
      </mesh>
      <EffectComposer>
        <Bloom intensity={1.4} luminanceThreshold={0.4} mipmapBlur />
        <Noise opacity={0.06} />
        <Vignette darkness={0.55} offset={0.3} />
      </EffectComposer>
    </ThreeCanvas>
  );
};

const Scene: React.FC = () => (
  <AbsoluteFill style={{background: '#000'}}>
    <World />
  </AbsoluteFill>
);

registerRoot(() => (
  <Composition id="ThreeFxTest" component={Scene} durationInFrames={90} fps={30} width={W} height={H} />
));
