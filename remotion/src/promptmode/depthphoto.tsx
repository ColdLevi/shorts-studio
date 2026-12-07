import React, { useEffect, useMemo, useState } from "react";
import { continueRender, delayRender, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import * as THREE from "three";

export type DepthMove = "push" | "pull" | "left" | "right" | "rise" | "orbit";

export type DepthPhotoProps = {
  id: string;            // photo id; files gen/<id>.jpg and gen/<id>_depth.png were made before the render
  move?: DepthMove;      // camera move: push in, pull back, drift left or right, rise, or a slow orbit
  amount?: number;       // strength of the move and of the depth, 0.3 to 1.5, default 1
  focus?: number;        // 0 far to 1 near: the depth that stays still, default 0.45
  duration?: number;     // frames the move lasts; default: the whole scene
};

const load = (url: string) => fetchImage(url);

// Fetch the file as raw data first, so a failure can say what the server answered.
const fetchImage = async (url: string): Promise<HTMLImageElement> => {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url} answered ${r.status}`);
  const blob = await r.blob();
  if (blob.size < 100) throw new Error(`${url} is only ${blob.size} bytes`);
  const obj = URL.createObjectURL(blob);
  return await new Promise<HTMLImageElement>((res, rej) => {
    const im = new Image();
    im.onload = () => res(im);
    im.onerror = () => rej(new Error(`${url} (${blob.type || "no type"}, ${blob.size} bytes) is not a picture the browser can open`));
    im.src = obj;
  });
};

// A photo bent into shallow 3D by its depth map, with the camera moving through it.
export const DepthPhoto: React.FC<DepthPhotoProps> = ({ id, move = "push", amount = 1, focus = 0.45, duration }) => {
  const f = useCurrentFrame();
  const { width, height, durationInFrames } = useVideoConfig();
  const [data, setData] = useState<{ tex: THREE.Texture; depth: Float32Array; cols: number; rows: number; aspect: number } | null>(null);
  const [handle] = useState(() => delayRender("depth photo " + id, { timeoutInMilliseconds: 60000 }));
  const [err, setErr] = useState<string | null>(null);
  const [released, setReleased] = useState(false);

  useEffect(() => {
    let alive = true;
    (async () => {
      try {
        const [photo, dm] = await Promise.all([load(staticFile(`gen/${id}.jpg`)), load(staticFile(`gen/${id}_depth.png`))]);
        const cols = 160, rows = Math.round(cols * (photo.height / photo.width));
        const c = document.createElement("canvas");
        c.width = cols + 1; c.height = rows + 1;
        const ctx = c.getContext("2d")!;
        ctx.drawImage(dm, 0, 0, cols + 1, rows + 1);
        const px = ctx.getImageData(0, 0, cols + 1, rows + 1).data;
        const depth = new Float32Array((cols + 1) * (rows + 1));
        for (let i = 0; i < depth.length; i++) depth[i] = px[i * 4] / 255;
        const tex = new THREE.Texture(photo);
        tex.colorSpace = THREE.SRGBColorSpace;
        tex.needsUpdate = true;
        if (alive) setData({ tex, depth, cols, rows, aspect: photo.width / photo.height });
      } catch (e) {
        console.error(e);
        if (alive) setErr(String((e as Error)?.message || e));
      }
    })();
    return () => { alive = false; };
  }, [id]);

  // release the render only after the picture is on screen and the 3D scene had time to draw it
  useEffect(() => {
    if (!data && !err) return;
    let a = 0, b = 0, t = 0;
    a = requestAnimationFrame(() => {
      b = requestAnimationFrame(() => {
        t = window.setTimeout(() => { if (!released) { setReleased(true); continueRender(handle); } }, 300);
      });
    });
    return () => { cancelAnimationFrame(a); cancelAnimationFrame(b); window.clearTimeout(t); };
  }, [data, err, handle, released]);

  const geo = useMemo(() => {
    if (!data) return null;
    const { cols, rows, depth, aspect } = data;
    const h = 12.5, w = h * aspect;   // a little larger than the frame so the camera never sees an edge
    const g = new THREE.PlaneGeometry(w, h, cols, rows);
    const p = g.attributes.position as THREE.BufferAttribute;
    for (let i = 0; i < p.count; i++) p.setZ(i, (depth[i] - focus) * 3.2 * amount);
    p.needsUpdate = true;
    return g;
  }, [data, amount, focus]);

  if (err) {
    return <div style={{ position: "absolute", inset: 0, background: "#300", color: "#fff", font: "bold 44px monospace", padding: 60 }}>depth photo error: {err}</div>;
  }
  if (!data || !geo) return null;
  const len = duration ?? durationInFrames;
  const t = interpolate(f, [0, len], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: (x) => x * x * (3 - 2 * x) });
  const a = amount * 1.7;   // bolder: photos must clearly move, not sit like slides
  const pos: [number, number, number] = [0, 0, 0];
  const rot: [number, number, number] = [0, 0, 0];
  let z = 9.2;
  if (move === "push") { z = 11.8 - 3.4 * a * t; pos[0] = (-0.5 + 1.0 * t) * a; pos[1] = 0.25 * a * t; }
  else if (move === "pull") { z = 7.4 + 3.4 * a * t; pos[0] = (0.5 - 1.0 * t) * a; pos[1] = -0.25 * a * t; }
  else if (move === "left") { pos[0] = (0.9 - 1.8 * t) * a; z = 9.6; }
  else if (move === "right") { pos[0] = (-0.9 + 1.8 * t) * a; z = 9.6; }
  else if (move === "rise") { pos[1] = (-0.8 + 1.6 * t) * a; z = 9.8; }
  else { pos[0] = Math.sin(t * Math.PI * 2 * 0.5) * 0.9 * a; rot[1] = -pos[0] * 0.03; z = 9.6 - 0.8 * t * a; }
  const fov = 2 * Math.atan((10 / 2) / 11.2) * (180 / Math.PI);

  return (
    <ThreeCanvas width={width} height={height} camera={{ position: [pos[0], pos[1], z], fov, near: 0.1, far: 60 }}>
      <mesh geometry={geo} rotation={rot}>
        <meshBasicMaterial map={data.tex} toneMapped={false} />
      </mesh>
    </ThreeCanvas>
  );
};
