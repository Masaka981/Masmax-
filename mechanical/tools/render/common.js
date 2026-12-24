// Shared Playwright setup for the mechanical renders.
const fs = require('fs'), path = require('path');
const ROOT = path.resolve(__dirname, '../..');
function threePath() {
  const dirs = [process.env.THREE_DIR, process.cwd(), __dirname].filter(Boolean);
  for (const d of dirs) for (const f of ['node_modules/three/build/three.min.js', 'three.min.js']) if (fs.existsSync(path.join(d, f))) return path.join(d, f);
  throw new Error('three.min.js (three@0.149) not found: set THREE_DIR');
}
function readSTL(file) {           // ASCII or binary STL -> flat Float32 vertex array
  const buf = fs.readFileSync(file);
  if (buf.slice(0, 5).toString() === 'solid' && buf.indexOf('facet') > 0) {
    const out = [], re = /vertex\s+(\S+)\s+(\S+)\s+(\S+)/g, s = buf.toString(); let m;
    while ((m = re.exec(s))) out.push(+m[1], +m[2], +m[3]);
    return out;
  }
  const n = buf.readUInt32LE(80), out = [];
  for (let i = 0; i < n; i++) for (let v = 0; v < 3; v++) for (let k = 0; k < 3; k++) out.push(buf.readFloatLE(84 + i * 50 + 12 + v * 12 + k * 4));
  return out;
}
async function openScene(W, H, opts = {}) {
  const {chromium} = require('playwright');
  const browser = await chromium.launch({args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']});
  const page = await browser.newPage({viewport: {width: W, height: H}});
  page.on('pageerror', e => console.error('PAGE ERROR', e.message));
  page.on('console', m => { if (m.type() === 'error') console.error('console:', m.text()); });
  await page.setContent(`<!doctype html><html><head><meta charset="utf-8"><style>
    body{margin:0;overflow:hidden;font-family:'DejaVu Sans',Arial,sans-serif}
    #ov{position:absolute;left:0;top:0}
    .ld{stroke:#10202c;stroke-width:2}.dot{fill:#ffd23f;stroke:#10202c;stroke-width:2}
    .lb{fill:rgba(255,255,255,0.93);stroke:#10202c;stroke-width:1.5}
    .l1{font-size:17px;font-weight:bold;fill:#10202c}.l2{font-size:14.5px;fill:#33434f}
    .hd{fill:rgba(16,28,40,0.84)}.t{font-size:30px;font-weight:bold;fill:#fff}.s{font-size:18px;fill:#cfe3f2}
    .ft{fill:rgba(16,28,40,0.75)}.n{font-size:17px;fill:#fff}
  </style></head><body><div id="stage"></div><svg id="ov" width="${W}" height="${H}"></svg></body></html>`);
  await page.addScriptTag({path: threePath()});
  const P = JSON.parse(fs.readFileSync(path.join(ROOT, 'build/params.json')));
  await page.evaluate(([w, h, p]) => { window.W = w; window.H = h; window.MP = p; }, [W, H, P]);
  for (const f of fs.readdirSync(path.join(ROOT, 'build/asm')).filter(f => f.endsWith('.stl')))
    await page.evaluate(([n, a]) => { (window.STLS = window.STLS || {})[n] = a; }, [f.replace('.stl', ''), readSTL(path.join(ROOT, 'build/asm', f))]);
  if (opts.print) for (const f of fs.readdirSync(path.join(ROOT, 'stl')).filter(f => f.endsWith('.stl')))
    await page.evaluate(([n, a]) => { (window.PSTLS = window.PSTLS || {})[n] = a; }, [f.replace('.stl', ''), readSTL(path.join(ROOT, 'stl', f))]);
  await page.addScriptTag({path: path.join(__dirname, 'mech_scene.js')});
  await page.evaluate(() => API.build());
  return {browser, page, ROOT};
}
module.exports = {openScene, ROOT};
