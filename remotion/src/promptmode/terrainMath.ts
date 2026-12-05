// Pure landscape maths: height and colour for each point of the ground.
export type Noise = (x: number, y: number) => number; // returns -1 to 1
export type Kind = "mountains" | "canyon";

const clamp = (v: number) => Math.max(0, Math.min(1, v));
const smooth = (a: number, b: number, v: number) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };

const fbm = (n: Noise, x: number, y: number, octaves: number) => {
  let sum = 0, amp = 0.5, f = 1;
  for (let i = 0; i < octaves; i++) { sum += amp * n(x * f, y * f); amp *= 0.5; f *= 2.05; }
  return sum;
};

const ridged = (n: Noise, x: number, y: number) => {
  let sum = 0, amp = 0.55, f = 1, prev = 1;
  for (let i = 0; i < 6; i++) {
    const r = (1 - Math.abs(n(x * f, y * f))) ** 2;
    sum += amp * r * prev; prev = r; amp *= 0.52; f *= 2.1;
  }
  return sum;
};

// Distance from the winding river that runs along the z axis.
const riverDistance = (n: Noise, x: number, z: number) =>
  Math.abs(x - Math.sin(z * 0.3) * 1.8 - n(z * 0.12, 7.3) * 1.2);

export const height = (n: Noise, kind: Kind, x: number, z: number): number => {
  if (kind === "mountains") {
    // low valley in the middle, tall peaks behind and to the sides, low ground near the viewer
    const mask = 0.15 + 0.85 * smooth(1, 9, Math.abs(x) * 0.8 + Math.max(0, -z - 2));
    const near = 1 - 0.72 * smooth(0, 11, z);
    return ridged(n, x * 0.13, z * 0.13) * 6.4 * mask * near - 1.2;
  }
  const d = riverDistance(n, x, z) + fbm(n, x * 0.7, z * 0.7, 4) * 1.1;
  const wall = smooth(0.5, 5, d) * 4.4;
  const step = 0.55; // rock layers: flat ledges with steep faces
  const level = Math.floor(wall / step);
  const terraced = (level + smooth(0.55, 1, wall / step - level)) * step;
  return terraced - 3 + fbm(n, x * 1.5, z * 1.5, 3) * 0.22;
};

const mix = (a: number[], b: number[], t: number) => a.map((v, i) => v + (b[i] - v) * clamp(t));
const STRATA = [[122, 52, 36], [166, 76, 44], [196, 112, 62], [214, 154, 98], [158, 82, 54], [226, 178, 124]];

// slope: 0 = flat ground, 1 = vertical wall. Returns sRGB 0-255.
export const colour = (n: Noise, kind: Kind, x: number, z: number, h: number, slope: number): number[] => {
  const grain = fbm(n, x * 2.3, z * 2.3, 3);
  if (kind === "mountains") {
    let c = mix([46, 74, 40], [92, 104, 58], grain + 0.5);                 // forest and grass
    c = mix(c, [112, 100, 90], smooth(0.2, 1.2, h + grain));               // bare rock
    c = mix(c, [86, 78, 74], smooth(0.35, 0.65, slope));                   // steep dark rock
    const snow = smooth(1.7, 2.5, h + grain * 1.4) * (1 - smooth(0.55, 0.8, slope));
    return mix(c, [244, 247, 252], snow);
  }
  const band = (h + 3 + grain * 0.18) / 0.42;
  const i = Math.max(0, Math.floor(band));
  let c = mix(STRATA[i % STRATA.length], STRATA[(i + 1) % STRATA.length], smooth(0.7, 1, band - i));
  c = mix(c, [188, 128, 82], (1 - smooth(0.1, 0.35, slope)) * 0.5);        // dust on ledges
  return mix(c, [124, 104, 66], smooth(-2.45, -2.8, h));                   // river bank
};
