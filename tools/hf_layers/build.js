// node tools/hf_layers/build.js <out.js> : bundle the Studio layer components for HyperFrames.
const path = require('path');
const { createRequire } = require('module');
const root = path.resolve(__dirname, '../..');
const req = createRequire(path.join(root, 'remotion/package.json'));
const here = (f) => path.join(__dirname, f);
req('esbuild').build({
  entryPoints: [here('entry.tsx')], outfile: process.argv[2], bundle: true, format: 'iife', platform: 'browser',
  jsx: 'automatic', minify: true, logLevel: 'warning', nodePaths: [path.join(root, 'remotion/node_modules')],
  define: { 'process.env.NODE_ENV': '"production"' },
  plugins: [{ name: 'shim', setup(b) {
    b.onResolve({ filter: /^remotion$/ }, () => ({ path: here('shim.tsx') }));
    b.onResolve({ filter: /^remotion-real$/ }, () => ({ path: req.resolve('remotion') }));
    b.onResolve({ filter: /^\.\/assets$/ }, (a) => (a.importer.includes('studio') ? { path: here('assets.ts') } : undefined));
  } }],
}).catch(() => process.exit(1));
