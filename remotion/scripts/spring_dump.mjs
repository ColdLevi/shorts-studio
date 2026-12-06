import { createRequire } from 'module';
const { spring } = createRequire(import.meta.url)('remotion');
const configs = { title: { damping: 11, stiffness: 200 }, sub: { damping: 16 }, heading: { damping: 18 }, counter: { damping: 9, stiffness: 180 } };
const out = {};
for (const fps of [24, 30]) {
  for (const [name, config] of Object.entries(configs)) {
    out[name + '@' + fps] = Array.from({ length: 121 }, (_, f) => spring({ frame: f, fps, config }));
  }
}
console.log(JSON.stringify(out));
