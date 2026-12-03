import fs from 'node:fs';
const eye = c => `<svg viewBox="0 0 200 200" width="420" height="420" fill="none" stroke="${c}" stroke-width="8" stroke-linecap="round"><path d="M20 100 Q100 20 180 100 Q100 180 20 100Z"/><circle cx="100" cy="100" r="28"/><circle cx="100" cy="100" r="9" fill="${c}"/></svg>`;
const scenes = [
 {name:'GOOD eye',hero:'#ffffff',svg:eye('#1b2a49').replace('width="420" height="420"','width="560" height="560"')},
 {name:'BAD tiny',hero:'#ffffff',svg:eye('#1b2a49').replace('width="420" height="420"','width="90" height="90"')},
 {name:'BAD off-centre',hero:'#ffffff',svg:`<svg viewBox="0 0 200 200" width="520" height="520" fill="none" stroke="#1b2a49" stroke-width="8"><circle cx="150" cy="60" r="40"/><path d="M110 100 L190 100"/></svg>`},
 {name:'BAD low contrast',hero:'#ffffff',svg:eye('#f2f2f2').replace('width="420" height="420"','width="560" height="560"')},
 {name:'BAD invisible',hero:'#ffffff',svg:eye('#1b2a49').replace('<svg ','<svg opacity="0" ').replace('width="420" height="420"','width="560" height="560"')},
 {name:'BAD huge',hero:'#ffffff',svg:eye('#1b2a49').replace('width="420" height="420"','width="1300" height="1300"')},
 {name:'BAD no stroke',hero:'#ffffff',svg:`<svg viewBox="0 0 200 200" width="560" height="560" fill="none"><circle cx="100" cy="100" r="60"/></svg>`},
];
fs.writeFileSync('scenes.json',JSON.stringify({width:1080,height:1920,scenes:scenes.map(({hero,svg})=>({hero,svg}))}));
fs.writeFileSync('names.json',JSON.stringify(scenes.map(s=>s.name)));
