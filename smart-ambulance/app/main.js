import { CONFIG } from './config.js';
import { LeafletProvider, GoogleProvider } from './map-providers.js';
import { CityMap } from './city-map.js';
import { LiveChart } from './charts.js';
import { FlowView } from './flow.js';
import { SimSource, ServerSource, UsbSource } from './sources.js';

const $ = (id) => document.getElementById(id);
const SOURCES = { sim: SimSource, server: ServerSource, usb: UsbSource };
const WORD = { R: 'red', Y: 'yellow', G: 'green' };
let source = null, state = null, message = '', running = true, history = [];

// ---- Map ----
let provider;
try {
  provider = CONFIG.mapProvider === 'google' ? await GoogleProvider.create($('map'), CONFIG.googleMapsKey) : new LeafletProvider($('map'));
} catch (e) { message = `${e.message}. Using OpenStreetMap.`; provider = new LeafletProvider($('map')); }
const map = new CityMap(provider);
map.fit(); map.draw();
const mapSize = new ResizeObserver(() => map.fit()); mapSize.observe($('map'));
matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => map.draw());
const themeWatch = new MutationObserver(() => map.draw());
themeWatch.observe(document.documentElement, { attributeFilter: ['data-theme'] });
$('base').onchange = () => map.setBase($('base').value);
$('fit').onclick = () => map.fit();

// ---- Views ----
const flow = new FlowView($('flow'), $('log'));
const charts = [
  new LiveChart($('cRoll'), ['chassisRoll', 'deckRoll'], { min: 4, unit: '°' }),
  new LiveChart($('cPitch'), ['chassisPitch', 'deckPitch'], { min: 4, unit: '°' }),
  new LiveChart($('cVib'), ['chassisVib', 'deckVib'], { min: 1, zero: true, digits: 2 }),
];
const rms = (list) => (list.length ? Math.sqrt(list.reduce((a, v) => a + v * v, 0) / list.length) : null);

function record(st) {
  const v = st.vehicle, p = st.phone;
  const row = { t: st.time };
  if (v) Object.assign(row, {
    deckRoll: v.hasDeck ? v.deckRoll : null, deckPitch: v.hasDeck ? v.deckPitch : null, deckVib: v.hasDeck ? v.deckVib : null,
    chassisRoll: v.hasChassis ? v.chassisRoll : null, chassisPitch: v.hasChassis ? v.chassisPitch : null, chassisVib: v.hasChassis ? v.chassisVib : null,
  });
  // Without the Arduino, a phone fixed to the chassis fills in the chassis line.
  else if (p) Object.assign(row, { chassisRoll: p.roll, chassisPitch: p.pitch, chassisVib: p.vib });
  else return;
  if (history.length && row.t <= history.at(-1).t) { if (row.t < history.at(-1).t) history = []; else return; }
  history.push(row);
  while (history[0].t < row.t - 20) history.shift();
}

const sentence = (st) => {
  if (message) return message;
  if (st.s === null) return 'Waiting for the vehicle.';
  if (st.trip.done) return `Arrived at the hospital in ${Math.round(st.trip.seconds)} seconds.`;
  if (!st.next) return 'Last crossing passed. Heading for the hospital.';
  const l = st.lights.find((x) => x.id === st.next.id);
  const stopped = st.vehicle && st.vehicle.speed < 5 && st.next.dist < 12;
  if (l.granted) return `${st.next.name} is green for the ambulance.`;
  if (l.priority) return `${st.next.name} is changing for the ambulance.`;
  if (stopped) return `Waiting at a red light at ${st.next.name}.`;
  return `On the way to ${st.next.name}.`;
};
const put = (id, text) => { const e = $(id); if (e.textContent !== text) e.textContent = text; };

function render() {
  requestAnimationFrame(render);
  const st = state; if (!st) return; state = null;
  map.update(st);
  flow.update(st, source?.label ?? '');
  put('summary', sentence(st));
  const l = st.next && st.lights.find((x) => x.id === st.next.id);
  put('nextLabel', st.next ? st.next.name : 'Next stop');
  put('nextDist', st.next ? `${Math.round(st.next.dist)} mm` : 'Hospital');
  put('nextLight', !st.next ? 'No more crossings' : `Light is ${WORD[l[l.id === 1 ? 'NS' : 'EW']]}. Asks for green at ${st.triggerMm} mm.`);
  put('tripTime', `${Math.round(st.trip.seconds)} s`);
  put('tripWait', `${Math.round(st.trip.waiting)} s`);
  put('speed', st.vehicle ? `${Math.round(st.vehicle.speed)} mm/s` : '–');
  if (document.activeElement !== $('priority')) $('priority').checked = st.priorityOn;
  if (st.vehicle) {
    $('stab').checked = st.vehicle.stabilise;
    if (document.activeElement !== $('src')) $('src').value = st.vehicle.source;
  }

  const col = (k) => history.map((h) => h[k]).filter((v) => v != null);
  const angle = (a, b) => rms(history.filter((h) => h[a] != null && h[b] != null).map((h) => Math.hypot(h[a], h[b])));
  const f = (v, d, u) => (v == null ? '–' : `${v.toFixed(d)}${u}`);
  const tc = angle('chassisRoll', 'chassisPitch'), td = angle('deckRoll', 'deckPitch'), vc = rms(col('chassisVib')), vd = rms(col('deckVib'));
  put('tChassis', f(tc, 1, '°')); put('tDeck', f(td, 1, '°'));
  put('vChassis', f(vc, 2, ' m/s²')); put('vDeck', f(vd, 2, ' m/s²'));
  put('rideNote', `RMS over the last 20 seconds. ${source?.sim ? 'These readings are simulated.' : tc == null && td != null ? 'No chassis sensor is fitted.' : ''}`.trim());
  charts.forEach((c) => c.set(history));
  if ($('table').closest('details').open) {
    const cols = [['t', 'Time, s', 1], ['chassisRoll', 'Chassis roll', 1], ['deckRoll', 'Deck roll', 1], ['chassisPitch', 'Chassis pitch', 1], ['deckPitch', 'Deck pitch', 1], ['chassisVib', 'Chassis vib.', 2], ['deckVib', 'Deck vib.', 2]];
    $('table').innerHTML = `<tr>${cols.map((c) => `<th>${c[1]}</th>`).join('')}</tr>${history.slice(-10).reverse().map((r) => `<tr>${cols.map(([k, , d]) => `<td>${r[k] == null ? '–' : Number(r[k]).toFixed(d)}</td>`).join('')}</tr>`).join('')}`;
  }
  const p = st.phone;
  put('phoneState', !p ? 'No phone connected.' : p.usable ? `Phone connected, accurate to ${Math.round(p.accuracy)} m.`
    : `Phone connected but not used: ${p.off > 60 ? `${p.off > 5000 ? `${Math.round(p.off / 1000)} km` : `${Math.round(p.off)} m`} from the route` : `accuracy is only ${Math.round(p.accuracy)} m`}.`);
  if (originKey(st.origin) !== originKey(map.origin)) { map.draw(st.origin); map.fit(); showOrigin(); }
}
const originKey = (o) => `${o.lat},${o.lng}`;
const showOrigin = () => { $('lat').value = map.origin.lat.toFixed(5); $('lng').value = map.origin.lng.toFixed(5); };
showOrigin();

// ---- Controls ----
const line = (text) => source?.send({ cmd: 'line', line: text });
const setRunning = (on) => { running = on; $('run').textContent = on ? 'Pause' : 'Drive on'; };
let lastTrip = null;
$('run').onclick = () => { if (doneNow) { restart(); return; } setRunning(!running); line(`RUN,${running ? 1 : 0}`); };
$('reset').onclick = () => restart();
function restart() { doneNow = false; line('RESET'); setRunning(true); line('RUN,1'); }
$('priority').onchange = (e) => source?.send({ cmd: 'priority', on: e.target.checked });
$('stab').onchange = (e) => line(`STAB,${e.target.checked ? 1 : 0}`);
$('road').onchange = (e) => line(`ROAD,${e.target.value}`);
$('src').onchange = (e) => line(`SRC,${e.target.value}`);
$('cal').onclick = () => line('CAL');
$('originForm').onsubmit = (e) => {
  e.preventDefault();
  const lat = parseFloat($('lat').value), lng = parseFloat($('lng').value);
  if (Math.abs(lat) <= 85 && Math.abs(lng) <= 180) source?.send({ cmd: 'origin', lat, lng });
  else put('phoneState', 'Enter a latitude from -85 to 85 and a longitude from -180 to 180.');
};

// ---- Source switching ----
let doneNow = false, turn = 0;
async function use(name) {
  const mine = ++turn, old = source; source = null;
  await old?.close();
  history = []; message = ''; lastTrip = null; setRunning(true); doneNow = false; put('last', '');
  const next = new SOURCES[name]();
  try {
    await next.open((st) => {
      if (source !== next) return;
      record(st); state = st;
      const sim = !!next.sim;
      $('roadField').hidden = !sim; $('srcField').hidden = sim; $('cal').hidden = sim;
      if (st.trip.done && !doneNow) {
        doneNow = true; $('run').textContent = 'Drive again';
        const text = `${Math.round(st.trip.seconds)} s ${st.priorityOn ? 'with' : 'without'} priority`;
        put('last', lastTrip ? `This trip: ${text}. The one before: ${lastTrip}.` : `This trip: ${text}. Switch priority off and drive again to compare.`);
        lastTrip = text;
      } else if (!st.trip.done && doneNow) { doneNow = false; setRunning(true); }
    }, (text) => { message = text; if (text) put('summary', text); });
    if (mine !== turn) { next.close(); return; }
    source = next;
    if (name === 'sim') line(`ROAD,${$('road').value}`);
  } catch (e) {
    if (mine !== turn) return;
    $('source').value = 'sim';
    await use('sim');
    message = e.name === 'NotFoundError' ? 'No Arduino was chosen. Showing the simulation.' : `${e.message}. Showing the simulation.`;
    setTimeout(() => { message = ''; }, 8000);
  }
}
$('source').onchange = (e) => use(e.target.value);
render();
// The edge server marks its pages; anywhere else the page starts with its own simulation.
const served = location.protocol.startsWith('http') && await fetch('/api/hello').then((r) => r.ok && r.json()).then((j) => j?.edge === true).catch(() => false);
$('source').value = served ? 'server' : 'sim';
use($('source').value);
