// Where the data comes from. Every source calls onState(snapshot) and accepts the same messages:
//   { cmd: 'line', line }  { cmd: 'priority', on }  { cmd: 'origin', lat, lng }
import { EdgeEngine } from '../core/edge.js';
import { VehicleSim } from '../core/vehicle-sim.js';

export function apply(edge, m) {
  if (m.cmd === 'line') return edge.command(m.line);
  if (m.cmd === 'priority') return edge.setPriority(m.on);
  if (m.cmd === 'origin') return edge.setOrigin(m);
  if (m.cmd === 'phone') return edge.fromPhone(m.fix);
}
/** Runs fn(dt) about 20 times a second; slow or hidden tabs do not cause a jump. */
function every(fn) {
  let last = performance.now();
  const id = setInterval(() => {
    const now = performance.now(), dt = Math.min((now - last) / 1000, 0.25); last = now;
    for (let left = dt; left > 1e-4; left -= 0.05) fn(Math.min(left, 0.05));
  }, 50);
  return () => clearInterval(id);
}

export class SimSource {
  label = 'Running in this page'; sim = true;
  async open(onState) {
    let edge;
    const car = new VehicleSim((l) => edge.fromVehicle(l));
    edge = new EdgeEngine({ toVehicle: (l) => car.receive(l) });
    this.edge = edge;
    this.stop = every((dt) => { car.step(dt); edge.tick(dt); onState(edge.snapshot()); });
  }
  send(m) { apply(this.edge, m); }
  close() { this.stop?.(); }
}

export class ServerSource {
  label = 'Connected';
  async open(onState, onStatus) {
    if (!location.protocol.startsWith('http')) throw new Error('Open this page from the edge server: npm start, then http://localhost:8080');
    this.closed = false;
    await new Promise((resolve, reject) => {
      const connect = (first) => {
        const ws = this.ws = new WebSocket(`${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws`);
        let opened = false;
        ws.onopen = () => { opened = true; onStatus(''); resolve(); };
        ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.type === 'state') { this.sim = m.sim; onState(m); } };
        ws.onclose = () => {
          if (this.closed) return;
          if (first && !opened) { reject(new Error('No edge server here. Start it with npm start and open http://localhost:8080')); return; }
          onStatus('Lost the server. Trying again.');
          setTimeout(() => { if (!this.closed) connect(false); }, 1500);
        };
      };
      connect(true);
    });
  }
  send(m) { if (this.ws?.readyState === 1) this.ws.send(JSON.stringify(m)); }
  close() { this.closed = true; this.ws?.close(); }
}

export class UsbSource {      // Web Serial: Chrome or Edge on a computer
  label = 'Running in this page';
  async open(onState, onStatus) {
    if (!('serial' in navigator)) throw new Error('This browser cannot use USB serial. Use Chrome or Edge on a computer, or the edge server.');
    this.port = await navigator.serial.requestPort();
    await this.port.open({ baudRate: 115200 });
    const writer = this.port.writable.getWriter(), enc = new TextEncoder();
    this.writer = writer;
    this.edge = new EdgeEngine({ toVehicle: (l) => writer.write(enc.encode(`${l}\n`)).catch(() => {}) });
    this.stop = every((dt) => { this.edge.tick(dt); onState(this.edge.snapshot()); });
    this.reader = this.port.readable.getReader();
    this.done = (async () => {
      const dec = new TextDecoder(); let buf = '';
      try {
        for (;;) {
          const { value, done } = await this.reader.read();
          if (done) break;
          buf += dec.decode(value, { stream: true });
          const lines = buf.split('\n'); buf = lines.pop().slice(-200);
          for (const l of lines) this.edge.fromVehicle(l);
        }
      } catch { onStatus('The Arduino was unplugged. Plug it in and choose Arduino on USB again.'); }
    })();
  }
  send(m) { apply(this.edge, m); }
  async close() {
    this.stop?.();
    try { await this.reader?.cancel(); this.reader?.releaseLock(); this.writer?.releaseLock(); await this.port?.close(); } catch { /* already gone */ }
  }
}
