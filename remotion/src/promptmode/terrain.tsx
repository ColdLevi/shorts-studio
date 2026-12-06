import React, { useMemo } from "react";
import { AbsoluteFill, random } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { noise2D } from "@remotion/noise";
import * as THREE from "three";
import { colour, height, Kind, Noise } from "./terrainMath";

export type TerrainProps = {
  kind: Kind;                 // "mountains" or "canyon"
  width: number;
  height: number;
  turn?: number;              // radians the land is rotated; animate slowly for a fly-around
  travel?: number;            // moves the viewer forward along the land
  lift?: number;              // camera height, default 6.5 (mountains) or 7.5 (canyon)
  sky?: [string, string];     // top and horizon colours; the horizon colour is also the haze
  sunColor?: string;
  seed?: string;
};

const SIZE = 44;
const SEGMENTS = 260;

const build = (kind: Kind, seed: string) => {
  const ox = random(seed + "x") * 100, oz = random(seed + "z") * 100;
  const n: Noise = (x, y) => noise2D(seed, x + ox, y + oz);
  const g = new THREE.PlaneGeometry(SIZE, SIZE, SEGMENTS, SEGMENTS);
  g.rotateX(-Math.PI / 2);
  const p = g.attributes.position as THREE.BufferAttribute;
  for (let i = 0; i < p.count; i++) p.setY(i, height(n, kind, p.getX(i), p.getZ(i)));
  g.computeVertexNormals();
  const normals = g.attributes.normal as THREE.BufferAttribute;
  const colours = new Float32Array(p.count * 3);
  const c = new THREE.Color();
  for (let i = 0; i < p.count; i++) {
    const [r, gr, b] = colour(n, kind, p.getX(i), p.getZ(i), p.getY(i), 1 - normals.getY(i));
    c.setRGB(r / 255, gr / 255, b / 255, THREE.SRGBColorSpace);
    colours.set([c.r, c.g, c.b], i * 3);
  }
  g.setAttribute("color", new THREE.BufferAttribute(colours, 3));
  return g;
};

const buildCache = new Map<string, THREE.BufferGeometry>();
const cachedBuild = (kind: Kind, seed: string) => {
  const k = kind + "|" + seed;
  let g = buildCache.get(k);
  if (!g) { g = build(kind, seed); buildCache.set(k, g); }
  return g;
};

export const Terrain: React.FC<TerrainProps> = ({ kind, width, height: h, turn = 0, travel = 0, lift,
  sky, sunColor = "#ffe2b8", seed = "land" }) => {
  const geometry = useMemo(() => cachedBuild(kind, seed), [kind, seed]);
  const [top, horizon] = sky ?? (kind === "canyon" ? ["#4f86c6", "#f1d3b0"] : ["#3f6fb5", "#cfe0f0"]);
  const camY = lift ?? (kind === "canyon" ? 7.5 : 6.5);
  return (
    <AbsoluteFill style={{ background: `linear-gradient(${top} 0%, ${horizon} 42%, ${horizon} 100%)` }}>
      <ThreeCanvas width={width} height={h} camera={{ position: [0, camY, 17], fov: 48 }}
        onCreated={({ camera }) => camera.lookAt(0, 0, -1)}>
        <fog attach="fog" args={[horizon, 18, 38]} />
        <hemisphereLight args={[horizon, "#4a3526", 1.1]} />
        <directionalLight position={[-9, 8, 4]} intensity={2.4} color={sunColor} />
        <group position={[0, 0, travel]} rotation={[0, turn, 0]}>
          <mesh geometry={geometry}>
            <meshStandardMaterial vertexColors roughness={0.95} />
          </mesh>
          {kind === "canyon" ? (
            <mesh position={[0, -2.72, 0]} rotation={[-Math.PI / 2, 0, 0]}>
              <planeGeometry args={[SIZE, SIZE]} />
              <meshStandardMaterial color="#2f7f86" roughness={0.25} metalness={0.2} />
            </mesh>
          ) : null}
        </group>
      </ThreeCanvas>
    </AbsoluteFill>
  );
};
