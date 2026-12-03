// inspect_art.mjs - real-browser inspector for per-scene SVG art.
// Usage: node inspect_art.mjs scenes.json > report.json
// scenes.json: {"width":1080,"height":1920,"scenes":[{"hero":"#ffffff","bg":"#101820","heroWidthPct":60,"svg":"<svg ...>"}]}
// Exit code 0 always; read "ok" per scene. Messages are written for the model to act on.
import { createRequire } from 'node:module';
import fs from 'node:fs';
const require = createRequire(import.meta.url);
let pw;
try { pw = require('playwright'); } catch { pw = require('/opt/npm-tools/node_modules/playwright'); }

const T = { minSize: 0.30, maxSize: 0.92, maxOff: 0.12, minContrast: 3.0, minInkPx: 1500, safe: 0.06 };

const inp = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const W = inp.width || 1080, H = inp.height || 1920;

function page(scene, withArt) {
  const hp = scene.heroWidthPct || 60;
  const d = Math.round(W * hp / 100);
  return `<!doctype html><html><body style="margin:0;width:${W}px;height:${H}px;background:${scene.bg || '#101820'};position:relative;overflow:hidden">
<div id="hero" style="position:absolute;left:${(W - d) / 2}px;top:${(H - d) / 2}px;width:${d}px;height:${d}px;border-radius:50%;background:${scene.hero || '#ffffff'}"></div>
<div id="art" style="position:absolute;left:${(W - d) / 2}px;top:${(H - d) / 2}px;width:${d}px;height:${d}px;display:flex;align-items:center;justify-content:center;overflow:visible"><style>#art svg{flex:none}</style>${withArt ? scene.svg : ''}</div>
</body></html>`;
}

const lum = (r, g, b) => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }; return .2126 * f(r) + .7152 * f(g) + .0722 * f(b); };
const ratio = (a, b) => { const x = lum(...a), y = lum(...b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
const parse = c => { const m = /rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)(?:,\s*([\d.]+))?/.exec(c); return m ? [+m[1], +m[2], +m[3], m[4] === undefined ? 1 : +m[4]] : null; };

const browser = await pw.chromium.launch();
const out = [];
for (let i = 0; i < inp.scenes.length; i++) {
  const s = inp.scenes[i], issues = [];
  const ctx = await browser.newPage({ viewport: { width: W, height: H } });
  await ctx.setContent(page(s, true));
  const m = await ctx.evaluate(() => {
    const hero = document.getElementById('hero').getBoundingClientRect();
    const svg = document.querySelector('#art svg');
    if (!svg) return { noSvg: true };
    const items = [...svg.querySelectorAll('path,circle,ellipse,rect,line,polyline,polygon,text')];
    let x1 = 1e9, y1 = 1e9, x2 = -1e9, y2 = -1e9; const cols = [];
    for (const e of items) {
      const cs = getComputedStyle(e);
      const r = e.getBoundingClientRect();
      const op = parseFloat(cs.opacity) * parseFloat(svg.style.opacity || 1);
      const fill = cs.fill, stroke = cs.stroke, sw = parseFloat(cs.strokeWidth) || 0;
      const drawn = op > 0.05 && cs.visibility !== 'hidden' && cs.display !== 'none' && (r.width > 0 || r.height > 0);
      const hasInk = (fill && fill !== 'none') || (stroke && stroke !== 'none' && sw > 0);
      if (!drawn || !hasInk) continue;
      x1 = Math.min(x1, r.left); y1 = Math.min(y1, r.top); x2 = Math.max(x2, r.right); y2 = Math.max(y2, r.bottom);
      cols.push({ fill: fill !== 'none' ? fill : null, stroke: stroke !== 'none' && sw > 0 ? stroke : null, op, area: r.width * r.height });
    }
    return { hero: { x: hero.left, y: hero.top, w: hero.width, h: hero.height }, n: items.length, drawn: cols.length, box: cols.length ? { x1, y1, x2, y2 } : null, cols };
  });
  if (m.noSvg) { issues.push('No <svg> found for this scene.'); out.push({ scene: i + 1, ok: false, issues }); await ctx.close(); continue; }
  const heroRGB = parse(await ctx.evaluate(() => getComputedStyle(document.getElementById('hero')).backgroundColor));
  const shotWith = await ctx.screenshot();
  await ctx.setContent(page(s, false));
  const shotWithout = await ctx.screenshot();
  // pixel diff inside hero region, done in-page via canvas
  const diff = await ctx.evaluate(async ([a, b, hx, hy, hw]) => {
    const load = u => new Promise(r => { const im = new Image(); im.onload = () => r(im); im.src = u; });
    const [A, B] = await Promise.all([load('data:image/png;base64,' + a), load('data:image/png;base64,' + b)]);
    const c = document.createElement('canvas'); c.width = A.width; c.height = A.height;
    const g = c.getContext('2d', { willReadFrequently: true });
    g.drawImage(A, 0, 0); const da = g.getImageData(0, 0, c.width, c.height).data;
    g.clearRect(0, 0, c.width, c.height); g.drawImage(B, 0, 0); const db = g.getImageData(0, 0, c.width, c.height).data;
    let n = 0; for (let k = 0; k < da.length; k += 4) if (Math.abs(da[k] - db[k]) + Math.abs(da[k + 1] - db[k + 1]) + Math.abs(da[k + 2] - db[k + 2]) > 40) n++;
    return n;
  }, [shotWith.toString('base64'), shotWithout.toString('base64'), m.hero.x, m.hero.y, m.hero.w]);
  await ctx.close();

  const hd = m.hero.w, hcx = m.hero.x + hd / 2, hcy = m.hero.y + hd / 2;
  const metrics = { inkPixels: diff, drawnShapes: m.drawn };
  if (!m.box) {
    issues.push('Nothing is drawn: every shape is hidden, has opacity ~0, zero stroke-width, or fill and stroke both "none". Give shapes a visible stroke or fill.');
  } else {
    const bw = m.box.x2 - m.box.x1, bh = m.box.y2 - m.box.y1;
    const size = Math.max(bw, bh) / hd, ox = ((m.box.x1 + m.box.x2) / 2 - hcx) / (hd / 2), oy = ((m.box.y1 + m.box.y2) / 2 - hcy) / (hd / 2);
    const off = Math.hypot(ox, oy);
    Object.assign(metrics, { sizeVsHero: +size.toFixed(2), centreOffset: +off.toFixed(2) });
    const inks = m.cols.map(c => ({ c: parse(c.stroke || c.fill), a: c.area, op: c.op })).filter(x => x.c).sort((a, b) => b.a - a.a).slice(0, 6);
    let worst = 99;
    for (const k of inks) worst = Math.min(worst, ratio(k.c, heroRGB));
    if (inks.length) metrics.worstContrast = +worst.toFixed(2);
    if (inks.length && worst < T.minContrast) issues.push(`Low contrast: the main strokes/fills reach only ${worst.toFixed(1)}:1 against the hero colour ${s.hero}. Use a colour at least ${T.minContrast}:1 away.`);
    else if (diff < 200) issues.push(`The drawing is effectively invisible (${diff} changed pixels). Check opacity, stroke-width and colours.`);
    if (size < T.minSize) issues.push(`The drawing is only ${Math.round(size * 100)}% of the hero width; it should be at least ${T.minSize * 100}%. Scale the viewBox content up.`);
    if (size > T.maxSize) issues.push(`The drawing is ${Math.round(size * 100)}% of the hero width and spills past it; keep it under ${T.maxSize * 100}%.`);
    if (off > T.maxOff) issues.push(`The drawing sits off-centre by ${Math.round(off * 100)}% of the hero radius (${ox > 0 ? 'right' : 'left'} ${Math.round(Math.abs(ox) * 100)}%, ${oy > 0 ? 'down' : 'up'} ${Math.round(Math.abs(oy) * 100)}%). Centre it on the viewBox middle.`);
    const sm = T.safe;
    if (m.box.x1 < W * sm || m.box.x2 > W * (1 - sm) || m.box.y1 < H * sm || m.box.y2 > H * (1 - sm)) issues.push('The drawing crosses the safe-area margin of the 1080x1920 canvas.');
  }
  out.push({ scene: i + 1, ok: issues.length === 0, metrics, issues });
}
await browser.close();
console.log(JSON.stringify({ allOk: out.every(o => o.ok), scenes: out }, null, 2));
