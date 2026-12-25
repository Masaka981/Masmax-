#!/usr/bin/env node
// Edge server: serves the app, runs the signal logic, bridges the two Arduinos.
//   npm start                                             simulated ambulance
//   npm start -- --vehicle /dev/ttyUSB0 --lights /dev/ttyACM0
//   npm start -- --list                                   show serial ports
// Options: --port 8080  --host 0.0.0.0  --baud 115200  --no-sim  --cert c.pem --key k.pem
import http from 'node:http';
import https from 'node:https';
import { readFileSync } from 'node:fs';
import { readFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';
import { WebSocketServer } from 'ws';
import { EdgeEngine } from '../core/edge.js';
import { VehicleSim } from '../core/vehicle-sim.js';

const { values: opt } = parseArgs({ options: {
  port: { type: 'string', default: '8080' }, host: { type: 'string', default: '127.0.0.1' },
  vehicle: { type: 'string' }, lights: { type: 'string' }, baud: { type: 'string', default: '115200' },
  cert: { type: 'string' }, key: { type: 'string' },
  'no-sim': { type: 'boolean', default: false }, list: { type: 'boolean', default: false },
} });

async function serial() {
  try { return (await import('serialport')).SerialPort; }
  catch { console.error('The serialport package is missing. Run: npm install'); process.exit(1); }
}
if (opt.list) {
  const ports = await (await serial()).list().catch((e) => { console.error(`Cannot list serial ports here: ${e.message}`); process.exit(1); });
  console.log(ports.length ? ports.map((p) => `${p.path}  ${p.manufacturer ?? ''}`).join('\n') : 'No serial ports found.');
  process.exit(0);
}

/** Opens a port, splits lines and reconnects. Returns a function that sends one line. */
async function openPort(device, baudRate, onLine) {
  const SerialPort = await serial();
  let port = null;
  const connect = () => {
    const p = new SerialPort({ path: device, baudRate }, (err) => {
      if (err) { console.error(`${device}: ${err.message}. Trying again in 3 s.`); setTimeout(connect, 3000); return; }
      console.log(`${device}: open`); port = p;
    });
    let buf = '';
    p.on('data', (d) => {
      buf += d.toString('latin1');
      const lines = buf.split('\n'); buf = lines.pop().slice(-200);
      lines.forEach(onLine);
    });
    p.on('error', () => {});
    p.on('close', () => { port = null; console.error(`${device}: disconnected. Trying again.`); setTimeout(connect, 3000); });
  };
  connect();
  return (line) => { if (port?.writable) port.write(`${line}\n`); };
}

// ---- Wire everything to the engine ----
let edge;
const simulated = !opt.vehicle && !opt['no-sim'];
const sim = simulated ? new VehicleSim((l) => edge.fromVehicle(l)) : null;
const toVehicle = opt.vehicle ? await openPort(opt.vehicle, +opt.baud, (l) => edge.fromVehicle(l)) : (l) => sim?.receive(l);
const toLights = opt.lights ? await openPort(opt.lights, 115200, (l) => { if (l.startsWith('ERR')) console.error(`Lights: ${l.trim()}`); }) : () => {};
edge = new EdgeEngine({ toVehicle, toLights });

// ---- Web server: only the app and core folders are public ----
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.png': 'image/png', '.woff2': 'font/woff2', '.txt': 'text/plain' };
async function handle(req, res) {
  const fail = (code, text) => { res.writeHead(code, { 'content-type': 'text/plain' }); res.end(text); };
  if (req.method !== 'GET' && req.method !== 'HEAD') return fail(405, 'Not allowed');
  let url;
  try { url = decodeURIComponent(new URL(req.url, 'http://x').pathname); } catch { return fail(400, 'Bad address'); }
  if (url === '/api/hello') { res.writeHead(200, { 'content-type': 'application/json' }); res.end('{"edge":true}'); return; }
  if (url === '/') { res.writeHead(302, { location: '/app/index.html' }); res.end(); return; }
  if (url === '/phone.html') { res.writeHead(302, { location: '/app/phone.html' }); res.end(); return; }
  const file = path.join(root, url), type = TYPES[path.extname(file)];
  if (!type || !['app', 'core'].some((d) => file.startsWith(path.join(root, d) + path.sep))) return fail(404, 'Not found');
  try { const body = await readFile(file); res.writeHead(200, { 'content-type': type, 'cache-control': 'no-cache' }); res.end(body); }
  catch { fail(404, 'Not found'); }
}
const server = opt.cert && opt.key
  ? https.createServer({ cert: readFileSync(opt.cert), key: readFileSync(opt.key) }, handle)
  : http.createServer(handle);

// ---- Live data ----
const sameSite = ({ req }) => { try { return new URL(req.headers.origin).host === req.headers.host; } catch { return !req.headers.origin; } };
const wss = new WebSocketServer({ server, path: '/ws', maxPayload: 4096, verifyClient: sameSite });
wss.on('error', () => {});     // reported by server.on('error')
wss.on('connection', (ws) => {
  ws.on('error', () => {});
  ws.on('message', (raw) => {
    let m; try { m = JSON.parse(raw); } catch { return; }
    if (m?.cmd === 'line') edge.command(m.line);
    else if (m?.cmd === 'priority') edge.setPriority(m.on === true);
    else if (m?.cmd === 'origin') edge.setOrigin({ lat: m.lat, lng: m.lng });
    else if (m?.cmd === 'phone') edge.fromPhone(m.fix);
  });
});
let last = performance.now();
setInterval(() => {
  const now = performance.now(), dt = Math.min((now - last) / 1000, 0.25); last = now;
  sim?.step(dt); edge.tick(dt);
  if (!wss.clients.size) return;
  const text = JSON.stringify({ ...edge.snapshot(), sim: simulated });
  for (const c of wss.clients) if (c.readyState === 1 && c.bufferedAmount < 1e5) c.send(text);
}, 50);

server.on('error', (e) => { console.error(e.code === 'EADDRINUSE' ? `Port ${opt.port} is in use. Try --port 8081` : e.message); process.exit(1); });
server.listen(+opt.port, opt.host, () => {
  const s = opt.cert ? 'https' : 'http';
  console.log(`App:   ${s}://${opt.host === '0.0.0.0' ? 'localhost' : opt.host}:${server.address().port}/`);
  console.log(simulated ? 'Vehicle: simulated (use --vehicle <port> for the Arduino)' : `Vehicle: ${opt.vehicle ?? 'none, phone only'}`);
  if (opt.host !== '127.0.0.1') console.log('Open to your whole network without a password. Use on a trusted network only.');
});
