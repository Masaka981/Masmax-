// Packs the app and its simulation into one HTML file that opens without a server.
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { build } from 'esbuild';

const root = new URL('..', import.meta.url), read = (p, enc = 'utf8') => readFile(new URL(p, root), enc);
const js = await build({ entryPoints: [new URL('app/main.js', root).pathname], bundle: true, format: 'esm', write: false, legalComments: 'none' });
const inline = async (css, dir) => {
  for (const [, file] of css.matchAll(/url\(([^)"']+)\)/g)) {
    if (file.startsWith('data:') || file.startsWith('#')) continue;
    const type = file.endsWith('.woff2') ? 'font/woff2' : 'image/png';
    css = css.replaceAll(`url(${file})`, `url(data:${type};base64,${await read(dir + file, 'base64')})`);
  }
  return css;
};
const safe = (s) => s.replaceAll('</script', '<\\/script');
let html = await read('app/index.html');
const swap = (a, b) => { if (!html.includes(a)) throw new Error(`Not found in index.html: ${a}`); html = html.replace(a, () => b); };
swap('<link rel="stylesheet" href="vendor/leaflet.css">', `<style>${await inline(await read('app/vendor/leaflet.css'), 'app/vendor/')}</style>`);
swap('<link rel="stylesheet" href="style.css">', `<style>${await inline(await read('app/style.css'), 'app/')}</style>`);
swap('<script src="vendor/leaflet.js"></script>', `<script>${safe(await read('app/vendor/leaflet.js'))}</script>`);
swap('<script type="module" src="main.js"></script>', `<script type="module">${safe(js.outputFiles[0].text)}</script>`);
await mkdir(new URL('dist/', root), { recursive: true });
await writeFile(new URL('dist/smart-ambulance-demo.html', root), html);
console.log(`dist/smart-ambulance-demo.html  ${(html.length / 1024).toFixed(0)} KB`);
