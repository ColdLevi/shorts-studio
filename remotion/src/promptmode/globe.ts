// Procedural Earth globe for Remotion videos. Pure functions, no imports.
// globeSvg() returns one SVG string: shaded ocean sphere, projected continents, deserts, forests,
// ice caps, drifting clouds, atmosphere glow, and an optional cutaway that opens a wedge to reveal
// the real layers (crust, mantle, outer core, inner core).
type Pt = [number, number]; // [lon, lat] in degrees
const R = 50;
const RAD = Math.PI / 180;

const LAND: Record<string, Pt[]> = {
  northAmerica: [[-166,62],[-165,68],[-156,71],[-141,69.5],[-128,70],[-114,68],[-95,68.5],[-90,64],[-94,60],[-92,57],[-86,55],[-80,52],[-79,56],[-77,60],[-70,59],[-65,60],[-62,57],[-56,52],[-60,48],[-65,49],[-66,45],[-70,43],[-74,40],[-76,37],[-76,35],[-81,31],[-80,27],[-80,25.2],[-82,26],[-83,29.5],[-85,30],[-89,30],[-91,29],[-94,29.5],[-97,27],[-97.5,22],[-96,19],[-94,18],[-91,19],[-90,21],[-87,21],[-88,16],[-84,15.5],[-83,10],[-80,9],[-77.5,8.5],[-80,7.5],[-83,8],[-86,11],[-91,14],[-96,15.8],[-101,17.5],[-105.5,20],[-109,25],[-112.5,29.5],[-114.7,31.7],[-117,32.5],[-120.5,34.5],[-122.5,37.5],[-124,40.5],[-124.5,43],[-124,46.5],[-123,48.5],[-127,50.5],[-131,54],[-135,58],[-140,59.8],[-147,60.5],[-152,59],[-157,57],[-162,55.5],[-158,58.5],[-162,60]],
  greenland: [[-73,78],[-60,82],[-30,83.5],[-18,80],[-20,74],[-22,70],[-32,68],[-43,60],[-50,62],[-54,67],[-58,75]],
  baffin: [[-80,73.5],[-72,71.5],[-68,69],[-62,66.5],[-66,63.5],[-72,63.5],[-78,65],[-75,67.5],[-88,70]],
  victoria: [[-118,71],[-110,73],[-102,72],[-102,69.5],[-110,69],[-118,70]],
  ellesmere: [[-90,76.5],[-80,79.5],[-62,82.5],[-70,83],[-90,81.5],[-92,78]],
  southAmerica: [[-77.5,8.5],[-72,12],[-68,10.5],[-62,10.5],[-60,8],[-55,6],[-51,4.5],[-50,0],[-44,-2.5],[-38,-4],[-35,-7],[-35,-9.5],[-37.5,-13],[-39,-17],[-41,-22],[-45,-24],[-48.5,-26],[-48.7,-28.5],[-52,-32.5],[-55,-35],[-58,-34.5],[-57,-38],[-62,-39],[-65,-41],[-64.5,-43],[-67.5,-46.5],[-66,-48],[-69,-51.5],[-68.5,-53],[-71,-54],[-74,-52],[-75.5,-48],[-73.5,-42],[-73.5,-37],[-71.5,-30],[-70.5,-23],[-70.2,-18],[-75,-15],[-77.5,-11.5],[-79.5,-7],[-81,-5],[-80,-2],[-80,1],[-78.5,2.5],[-77.5,6]],
  africa: [[-17,21],[-16,16],[-17.5,14.5],[-15,11],[-13,8],[-8,4.5],[-4,5.2],[1,5.8],[5,6],[8.5,4.5],[9.5,3],[9.5,-1],[12,-5],[13.5,-9],[12.5,-13],[12,-17],[14.5,-22.5],[15.5,-27],[18,-32],[20,-34.8],[25,-34],[30,-31],[32.5,-27],[35,-24],[35.5,-20],[40,-16],[40.5,-11],[39,-6],[41,-1.5],[42.5,2],[46,5.5],[51,11.8],[48,11],[44,10.7],[43,12.5],[39.5,15.5],[37.3,19],[35,24],[32.8,29.5],[32,31.2],[28,31],[25,32],[20,32],[15,32.5],[11,33.5],[10,37],[5,36.8],[0,35.8],[-5,35.8],[-9,32],[-10,29],[-13,27.5],[-16,23]],
  eurasia: [[-9,37],[-8.8,41.5],[-9.3,43],[-2,43.6],[-1.3,46.2],[-4.7,48.4],[-1.5,48.7],[-1.2,49.7],[1.5,50.9],[4,51.5],[5,53.3],[8.5,53.8],[8.7,57],[10.5,57.7],[10.2,55.2],[12,54.2],[14.5,54],[19,54.5],[21,56.5],[23.5,59.4],[29,59.9],[25,60.2],[22.5,60],[21.3,61.5],[21.5,63.5],[25,65.2],[22,65.8],[17.5,62.5],[18.6,60],[16.5,57],[14.5,56],[12.8,55.5],[11.5,58.3],[8.5,58.2],[5.5,59.2],[5,61.5],[8,63.5],[12.5,66],[16,68.3],[20,69.8],[26,71],[31,70.3],[34,69.3],[40.5,67.8],[41,66.2],[35,64.3],[37.5,63.8],[40,64.8],[44,66.2],[43,68.5],[53,68.5],[60,69.2],[67,69],[69,73],[73,72.5],[80,73.2],[87,75.2],[100,77.7],[107,77.1],[113,74],[120,73],[129,71.5],[140,72.5],[150,71.5],[160,69.7],[170,70],[180,68.9],[180,65.5],[176,64.7],[179,62.5],[172,60.5],[166,60],[163,58.5],[162,56],[158,52.5],[156,51],[156,55],[156,58],[152,59.2],[143,59.2],[140,57.5],[137,54],[141,53],[140,48],[135,43.5],[131,42.5],[129.5,40.5],[129.4,37],[126.5,34.5],[126.2,37.8],[125,39.5],[121.5,39],[121.7,40.8],[118.5,39],[119,37.2],[122.5,37],[120.5,36],[119.5,34.5],[121.5,31.5],[122,29.5],[120,26],[117,23.5],[113,22],[109.5,21.5],[108,21.5],[106.7,20.2],[105.8,19],[109,15],[109,12],[105,8.7],[104.8,10.5],[100.8,13.3],[99.5,10.5],[100.5,7],[102.5,5.5],[103.5,1.5],[101.5,2.8],[100.3,6],[98.5,9],[98.3,13],[97.6,16.5],[94.5,16.2],[94.5,19],[92,21.5],[90,22],[86.5,20],[84.5,18.5],[80.3,15.7],[80.2,11],[78.2,8.3],[76.3,9.6],[73.8,16],[72.8,20.5],[70,21],[68.5,23.5],[66.5,25.3],[61.5,25.2],[57,25.8],[56.5,27],[52.5,27.5],[50,30],[48.5,30],[50,26.5],[51.5,24.5],[54,24.2],[56.3,26],[56.5,24],[58.5,23.5],[59.8,22.5],[57.7,19.5],[55,17],[52,16],[48,14],[43.5,12.7],[42.8,15],[39,21],[36.7,25.5],[35,28],[34.8,29.5],[34.5,31.3],[35.8,34.5],[36,36.7],[32,36.3],[29,36.5],[27,37],[26.3,39.5],[26.5,40.2],[24,40.6],[23.5,40.2],[24,38],[22.5,36.5],[21.5,37.5],[21,39.5],[19.5,41.5],[18.5,42.5],[15.5,44.5],[13.7,45.5],[12.3,45.2],[12.5,44],[14,42],[16,41.5],[18.5,40.2],[16.5,39.2],[16,38],[15.7,38],[15.9,40],[14,40.8],[12,41.8],[10.5,43],[8.7,44.4],[7,43.6],[4.5,43.4],[3,42.5],[3.2,41.8],[0.8,41],[-0.3,39.5],[-0.8,37.6],[-2,36.8],[-4.5,36.7],[-5.5,36],[-6.5,36.8]],
  britain: [[-5.5,50],[1.5,51],[1.7,52.8],[0,53.5],[-1.5,55],[-2,57.5],[-3.5,58.5],[-5,58.5],[-6,56.5],[-5,55],[-3,54.8],[-3,53.4],[-4.5,53.3],[-5,51.8],[-3.2,51.3]],
  ireland: [[-10,51.8],[-6,52],[-6,54],[-8,55.3],[-10,54]],
  iceland: [[-24,65.5],[-22,66.4],[-15,66.3],[-13.5,65],[-18,63.4],[-22,63.8]],
  honshu: [[130.5,31.5],[132,34],[135,34.5],[137,34.7],[140,35],[141,38.5],[141.5,41.5],[140,40],[139.8,38],[137,37],[135.5,35.7],[132.5,35.5],[131,34.5],[130.5,33.8]],
  hokkaido: [[140,42],[141.5,45.3],[145.5,43.3],[143,42]],
  sumatra: [[95.5,5.5],[98,4],[104,-1.5],[106,-3],[105.8,-5.8],[102,-4],[98.5,0.5]],
  java: [[105.5,-6.8],[108,-6.7],[111,-6.5],[114.5,-7.7],[114.5,-8.7],[108,-7.8]],
  borneo: [[109,1.5],[111,2],[113.5,3.2],[117,7],[119,5],[118,1],[116.5,-3.5],[114,-4],[111,-3],[109,-1.5]],
  newGuinea: [[131,-0.8],[135,-3.3],[141,-2.6],[145,-4.5],[147.5,-6],[150.5,-10.5],[146,-8],[143,-9],[141,-9],[138,-8.5],[135,-4.5],[132,-2.5]],
  australia: [[113.5,-22],[114,-26],[115,-33.5],[118,-35],[123.5,-34],[129,-31.5],[132,-31.5],[135.5,-34.8],[138,-35.5],[139,-37.3],[142,-38.3],[146,-39],[150,-37.5],[153,-31],[153.5,-27],[152.5,-24.5],[149,-21],[146.5,-19],[145.5,-15],[143.5,-14.5],[142.5,-10.7],[141.5,-13],[141.7,-16.5],[140,-17.5],[136.5,-15.7],[135.5,-12.2],[132,-11.3],[130,-12.3],[128,-14.8],[125,-14.3],[122,-17.5],[120,-19.5],[116,-20.7]],
  nzNorth: [[172.7,-34.5],[175.5,-37],[178.5,-37.7],[176.5,-40.5],[175,-41.5],[174.5,-39.5],[173,-39]],
  nzSouth: [[172.5,-40.5],[174,-41.5],[173,-43.5],[171,-44.5],[168.5,-46.5],[166.5,-46],[170,-43]],
  madagascar: [[49.3,-12],[50.5,-15.5],[49.5,-18],[47.5,-24.5],[45,-25.5],[43.8,-23],[44.5,-19.5],[44.3,-16.5],[47,-15]],
  cuba: [[-85,22],[-82,23.2],[-77,21.8],[-74.2,20.2],[-77.5,19.9],[-82,22]],
};
const ICE: Record<string, Pt[]> = {
  greenland: LAND.greenland,
  ellesmere: LAND.ellesmere,
  antarctica: [[-180,-78],[-165,-78.5],[-150,-77],[-135,-74.5],[-120,-74],[-105,-73.5],[-95,-72.5],[-80,-73],[-70,-70],[-62,-65],[-58,-63.8],[-62,-68],[-60,-73],[-55,-77.5],[-40,-78],[-30,-76],[-20,-72],[-10,-70.5],[0,-70],[15,-69.5],[30,-69.5],[45,-67.5],[60,-67],[68,-69.5],[75,-69.5],[90,-66.5],[105,-66.5],[120,-66.5],[135,-66.2],[150,-68.5],[160,-70.5],[165,-77.5],[172,-78],[180,-78]],
};
const SMOOTH_OFF = new Set(["antarctica"]);
const LAKES: Pt[][] = [
  [[28,41.5],[28.5,44],[30.5,46],[33,46],[35,45],[38,47],[41.5,42],[41,41],[36,41.5],[32,41.8]],
  [[47,45],[50,46.5],[53,45.5],[53.5,42],[53,39.5],[54,37.5],[50,37],[49,40],[47.5,43]],
];
const DESERT: Pt[][] = [
  [[-14,27],[-5,31],[10,32],[25,31],[33,28],[36,22],[33,17],[22,13],[10,14],[-5,16],[-16,18],[-17,22]],
  [[36,28],[44,30],[48,29],[52,24],[56,21],[52,16],[44,13],[40,19]],
  [[122,-22],[132,-20],[142,-24],[140,-30],[130,-31],[122,-28]],
  [[90,42],[105,45],[117,43],[110,37],[95,38]],
  [[18,-20],[26,-20],[25,-27],[19,-27]],
  [[-116,36],[-106,36],[-103,30],[-112,29]],
];
const FOREST: Pt[][] = [
  [[-74,-2],[-60,3],[-50,-1],[-52,-8],[-62,-12],[-72,-9]],
  [[12,3],[25,4],[30,-2],[22,-8],[14,-6]],
  [[95,22],[106,22],[108,12],[100,8],[96,14]],
  [[100,-1],[118,5],[116,-3],[104,-4]],
  [[-126,58],[-100,60],[-84,52],[-96,48],[-122,48]],
  [[30,62],[70,62],[100,60],[130,58],[130,52],[90,54],[40,55]],
];

// ---------- geometry
const area = (r: Pt[]) => { let a = 0; for (let i = 0; i < r.length; i++) { const p = r[i], q = r[(i + 1) % r.length]; a += p[0] * q[1] - q[0] * p[1]; } return a / 2; };
const chaikin = (r: Pt[], n: number): Pt[] => { for (let k = 0; k < n; k++) { const o: Pt[] = []; for (let i = 0; i < r.length; i++) { const a = r[i], b = r[(i + 1) % r.length]; o.push([0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]], [0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1]]); } r = o; } return r; };
const densify = (r: Pt[], step: number): Pt[] => { const o: Pt[] = []; for (let i = 0; i < r.length; i++) { const a = r[i], b = r[(i + 1) % r.length]; const dl = ((b[0] - a[0] + 540) % 360) - 180, n = Math.max(1, Math.ceil(Math.max(Math.abs(dl), Math.abs(b[1] - a[1])) / step)); for (let j = 0; j < n; j++) o.push([a[0] + dl * j / n, a[1] + (b[1] - a[1]) * j / n]); } return o; };
type V3 = [number, number, number];
const toVec = (p: Pt): V3 => { const l = p[0] * RAD, f = p[1] * RAD; return [Math.cos(f) * Math.sin(l), Math.sin(f), Math.cos(f) * Math.cos(l)]; };
const prep = (r: Pt[], smooth: boolean): V3[] => {
  if (smooth && area(r) > 0) r = r.slice().reverse();   // rings that are not smoothed (the polar cap) are already listed eastward          // clockwise as seen on a map
  if (smooth) r = chaikin(r, 2);
  return densify(r, 2.5).map(toVec);
};
const cache = new Map<string, V3[]>();
const ring = (key: string, r: Pt[], smooth = true): V3[] => { let v = cache.get(key); if (!v) { v = prep(r, smooth); cache.set(key, v); } return v; };

type View = { l0: number; f0: number };
const rot = (v: V3, c: View): V3 => {
  const cl = Math.cos(c.l0), sl = Math.sin(c.l0), cf = Math.cos(c.f0), sf = Math.sin(c.f0);
  const x = v[0] * cl - v[2] * sl, z1 = v[0] * sl + v[2] * cl;
  return [x, v[1] * cf - z1 * sf, v[1] * sf + z1 * cf];
};
const fx = (n: number) => (Math.round(n * 100) / 100).toString();

// A ring clipped to the visible hemisphere. Each visible run of the outline is closed with arcs along the limb:
// from where a run leaves the disc, walk clockwise along the limb to the next point where an outline enters.
function ringPath(vs: V3[], c: View): string {
  const n = vs.length, V = vs.map((v) => rot(v, c));
  const P = (x: number, y: number) => fx(x * R) + " " + fx(-y * R);
  if (V.every((v) => v[2] > 0)) return "M" + V.map((v) => P(v[0], v[1])).join("L") + "Z";
  let s0 = -1;
  for (let i = 0; i < n; i++) if (V[i][2] > 0 && V[(i + n - 1) % n][2] <= 0) { s0 = i; break; }
  if (s0 < 0) return "";
  const cross = (a: V3, b: V3): number[] => { const t = a[2] / (a[2] - b[2]); const x = a[0] + t * (b[0] - a[0]), y = a[1] + t * (b[1] - a[1]); const l = Math.hypot(x, y) || 1; return [x / l, y / l]; };
  type Run = { pts: number[][]; inA: number; outA: number };
  const runs: Run[] = [];
  const e0 = cross(V[(s0 + n - 1) % n], V[s0]);
  let cur: Run | null = { pts: [e0, [V[s0][0], V[s0][1]]], inA: Math.atan2(e0[1], e0[0]), outA: 0 };
  for (let k = s0; k < s0 + n - 1; k++) {
    const a = V[k % n], b = V[(k + 1) % n];
    if (cur) {
      if (b[2] > 0) cur.pts.push([b[0], b[1]]);
      else { const x = cross(a, b); cur.pts.push(x); cur.outA = Math.atan2(x[1], x[0]); runs.push(cur); cur = null; }
    } else if (b[2] > 0) {
      const e = cross(a, b);
      cur = { pts: [e, [b[0], b[1]]], inA: Math.atan2(e[1], e[0]), outA: 0 };
    }
  }
  if (cur) return "";
  const TAU = 2 * Math.PI, used = new Set<number>();
  let d = "";
  for (let r0 = 0; r0 < runs.length; r0++) {
    if (used.has(r0)) continue;
    const pts: number[][] = [];
    let r = r0, guard = 0;
    for (;;) {
      used.add(r); pts.push(...runs[r].pts);
      let best = -1, bd = 1e9;
      for (let j = 0; j < runs.length; j++) {
        let dl = (runs[r].outA - runs[j].inA) % TAU; if (dl < 0) dl += TAU;
        if (dl < bd) { bd = dl; best = j; }
      }
      const steps = Math.floor(bd / (6 * RAD));
      for (let i = 1; i <= steps; i++) { const t = runs[r].outA - (bd * i) / (steps + 1); pts.push([Math.cos(t), Math.sin(t)]); }
      if (best === r0 || used.has(best) || ++guard > runs.length) break;
      r = best;
    }
    d += "M" + pts.map((p) => P(p[0], p[1])).join("L") + "Z";
  }
  return d;
}
const paths = (rings: V3[][], c: View) => rings.map((r) => ringPath(r, c)).filter(Boolean).join("");

// ---------- clouds (deterministic)
const CLOUDS: { l: number; f: number; r: number; o: number }[] = (() => {
  let s = 12345; const rnd = () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
  const out: { l: number; f: number; r: number; o: number }[] = [];
  for (let i = 0; i < 38; i++) {
    const l = rnd() * 360 - 180, f = (rnd() - 0.5) * 120;
    const k = 3 + Math.floor(rnd() * 4);
    for (let j = 0; j < k; j++) out.push({ l: l + (rnd() - 0.5) * 14, f: f + (rnd() - 0.5) * 6, r: 1.7 + rnd() * 2.8, o: 0.26 + rnd() * 0.3 });
  }
  return out;
})();

export type GlobeOptions = {
  lon?: number;       // longitude facing the camera, degrees (animate this to spin the globe)
  lat?: number;       // latitude facing the camera, degrees (tilt), default 18
  cut?: number;       // 0 = whole planet, 1 = wedge fully open showing the layers
  cutAngle?: number;  // direction of the wedge in degrees (0 = right, 90 = up), default 35
  clouds?: boolean;   // default true
  id?: string;        // unique prefix when two globes share a frame
};

export function globeSvg(o: GlobeOptions = {}): string {
  const lon = o.lon ?? 0, lat = Math.max(-80, Math.min(80, o.lat ?? 18));
  const cut = Math.max(0, Math.min(1, o.cut ?? 0)), clouds = o.clouds !== false, id = (o.id || "gl").replace(/[^a-zA-Z0-9]/g, "");
  const c: View = { l0: lon * RAD, f0: lat * RAD };
  const landR = Object.keys(LAND).map((k) => ring("L" + k, LAND[k]));
  const land = paths(landR, c);
  const ice = paths(Object.keys(ICE).map((k) => ring("I" + k, ICE[k], !SMOOTH_OFF.has(k))), c);
  const lakes = paths(LAKES.map((r, i) => ring("K" + i, r)), c);
  const desert = paths(DESERT.map((r, i) => ring("D" + i, r)), c);
  const forest = paths(FOREST.map((r, i) => ring("F" + i, r)), c);

  let cl = "";
  if (clouds) {
    const drift = lon * 0.12;
    for (const p of CLOUDS) {
      const v = rot(toVec([p.l + drift, p.f]), c);
      if (v[2] < 0.04) continue;
      const sx = v[0] * R, sy = -v[1] * R, rr = p.r * RAD * R, sq = Math.max(0.22, v[2]);
      const ang = Math.atan2(sy, sx) / RAD + 90;
      cl += `<ellipse cx="${fx(sx)}" cy="${fx(sy)}" rx="${fx(rr * 1.5)}" ry="${fx(rr * sq)}" transform="rotate(${fx(ang)} ${fx(sx)} ${fx(sy)})" opacity="${fx(p.o * Math.min(1, v[2] * 2.5))}"/>`;
    }
  }

  const a0 = (o.cutAngle ?? 35) * RAD, span = cut * 100 * RAD, a1 = a0 + span;
  const P = (a: number, r: number) => `${fx(Math.cos(a) * r)} ${fx(-Math.sin(a) * r)}`;
  const wedge = `M0 0L${P(a0, 80)}A80 80 0 ${span > Math.PI ? 1 : 0} 0 ${P(a1, 80)}Z`;
  const keep = `M0 0L${P(a1, 80)}A80 80 0 ${2 * Math.PI - span > Math.PI ? 1 : 0} 0 ${P(a0 + 2 * Math.PI, 80)}Z`;
  const g = (s: string) => id + s;

  const defs = `<defs>
<radialGradient id="${g("oc")}" cx="0.36" cy="0.3" r="0.85"><stop offset="0" stop-color="#4fa3e8"/><stop offset="0.5" stop-color="#1f66b8"/><stop offset="1" stop-color="#0a2c64"/></radialGradient>
<linearGradient id="${g("ld")}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7a9f55"/><stop offset="1" stop-color="#4c8340"/></linearGradient>
<radialGradient id="${g("sh")}" cx="0.34" cy="0.3" r="0.95"><stop offset="0.38" stop-color="#010a22" stop-opacity="0"/><stop offset="0.8" stop-color="#010a22" stop-opacity="0.55"/><stop offset="1" stop-color="#010a22" stop-opacity="0.85"/></radialGradient>
<radialGradient id="${g("hl")}" cx="0.3" cy="0.24" r="0.5"><stop offset="0" stop-color="#fff" stop-opacity="0.26"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>
<radialGradient id="${g("rm")}" cx="0.5" cy="0.5" r="0.5"><stop offset="0.8" stop-color="#8fd0ff" stop-opacity="0"/><stop offset="0.97" stop-color="#8fd0ff" stop-opacity="0.42"/><stop offset="1" stop-color="#bfe6ff" stop-opacity="0.6"/></radialGradient>
<radialGradient id="${g("at")}" cx="0.5" cy="0.5" r="0.5"><stop offset="0.78" stop-color="#5fb4ff" stop-opacity="0"/><stop offset="0.86" stop-color="#5fb4ff" stop-opacity="0.5"/><stop offset="1" stop-color="#5fb4ff" stop-opacity="0"/></radialGradient>
<radialGradient id="${g("mn")}" cx="0.5" cy="0.5" r="0.5"><stop offset="0.5" stop-color="#ff8a3c"/><stop offset="1" stop-color="#b73a10"/></radialGradient>
<radialGradient id="${g("oi")}" cx="0.5" cy="0.5" r="0.5"><stop offset="0.35" stop-color="#ffc93c"/><stop offset="1" stop-color="#ff8d1f"/></radialGradient>
<radialGradient id="${g("ic")}" cx="0.42" cy="0.4" r="0.6"><stop offset="0" stop-color="#fffbe0"/><stop offset="1" stop-color="#ffe27a"/></radialGradient>
<filter id="${g("bl")}" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="0.8"/></filter>
<filter id="${g("bs")}" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="1.6"/></filter>
<clipPath id="${g("sp")}"><circle r="${R}"/></clipPath>
<clipPath id="${g("ln")}"><path d="${land}"/></clipPath>
<clipPath id="${g("kp")}"><path d="${keep}"/></clipPath>
<clipPath id="${g("wd")}"><path d="${wedge}"/></clipPath>
</defs>`;

  const halo = `<circle r="${R * 1.22}" fill="url(#${g("at")})"/>`;
  const surface = `<g${cut > 0 ? ` clip-path="url(#${g("kp")})"` : ""}>
<circle r="${R}" fill="url(#${g("oc")})"/>
<g clip-path="url(#${g("sp")})">
<path d="${land}" fill="url(#${g("ld")})"/>
<g clip-path="url(#${g("ln")})" filter="url(#${g("bl")})"><path d="${forest}" fill="#2c6a38" opacity="0.8"/><path d="${desert}" fill="#d4b983" opacity="0.88"/></g>
<path d="${ice}" fill="#f3f8fa"/>
<path d="${lakes}" fill="#1d63b5"/>
<g fill="#fff" filter="url(#${g("bs")})">${cl}</g>
<circle r="${R}" fill="url(#${g("sh")})"/>
<circle r="${R}" fill="url(#${g("hl")})"/>
<circle r="${R}" fill="url(#${g("rm")})"/>
</g></g>`;

  const inside = cut > 0 ? `<g clip-path="url(#${g("wd")})">
<circle r="${R}" fill="#4a3a2a"/>
<circle r="${R * 0.985}" fill="url(#${g("mn")})"/>
<circle r="${R * 0.546}" fill="#ffb02e" opacity="0.5" filter="url(#${g("bs")})"/>
<circle r="${R * 0.546}" fill="url(#${g("oi")})"/>
<circle r="${R * 0.191}" fill="url(#${g("ic")})"/>
<circle r="${R * 0.546}" fill="none" stroke="#fff3c4" stroke-opacity="0.45" stroke-width="0.4"/>
<circle r="${R * 0.191}" fill="none" stroke="#fff" stroke-opacity="0.6" stroke-width="0.4"/>
<circle r="${R * 0.985}" fill="none" stroke="#2a1c10" stroke-opacity="0.5" stroke-width="0.5"/>
<circle r="${R}" fill="url(#${g("sh")})" opacity="0.55"/>
<circle r="${R}" fill="url(#${g("hl")})" opacity="0.7"/>
<path d="M0 0L${P(a0, R)}M0 0L${P(a1, R)}" stroke="#000" stroke-opacity="0.35" stroke-width="0.8"/>
</g>` : "";

  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="-65 -65 130 130">${defs}${halo}${inside}${surface}</svg>`;
}
