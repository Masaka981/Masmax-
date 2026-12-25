// Small rolling line chart: two series, hover or touch to read values.
const NS = 'http://www.w3.org/2000/svg';
const SECONDS = 20;

export class LiveChart {
  /** keys: [chassis field, deck field]; min: smallest half-range (or range) of the y axis */
  constructor(el, keys, { min, zero = false, digits = 1, unit = '' }) {
    Object.assign(this, { el, keys, min, zero, digits, unit });
    this.svg = document.createElementNS(NS, 'svg');
    this.svg.innerHTML = '<g class="grid"></g><path class="a" fill="none" stroke-width="2" stroke-linejoin="round" style="stroke:var(--chassis)"/><path class="b" fill="none" stroke-width="2" stroke-linejoin="round" style="stroke:var(--deck)"/><line class="x" style="stroke:var(--soft)" visibility="hidden"/>';
    this.tip = document.createElement('div'); this.tip.className = 'tip'; this.tip.hidden = true;
    el.append(this.svg, this.tip);
    this.data = []; this.pointer = null;
    this.svg.addEventListener('pointermove', (e) => { this.pointer = e.clientX - this.svg.getBoundingClientRect().left; this.draw(); });
    this.svg.addEventListener('pointerleave', () => { this.pointer = null; this.draw(); });
    this.ro = new ResizeObserver(() => this.draw()); this.ro.observe(el);
  }
  set(data) { this.data = data; this.draw(); }
  draw() {
    const w = this.svg.clientWidth, h = this.svg.clientHeight, L = 34, R = 6, T = 10, B = 22, d = this.data;
    if (!w || !h) return;
    const [ka, kb] = this.keys;
    const peak = d.reduce((m, p) => Math.max(m, Math.abs(p[ka] ?? 0), Math.abs(p[kb] ?? 0)), 0);
    const top = [0.5, 1, 2, 4, 6, 8, 12, 20, 40, 90, 180].find((v) => v >= Math.max(this.min, peak)) ?? 180;
    const lo = this.zero ? 0 : -top, end = d.length ? d.at(-1).t : 0;
    const X = (t) => L + (w - L - R) * (1 - (end - t) / SECONDS), Y = (v) => T + (h - T - B) * (1 - (v - lo) / (top - lo));
    const ticks = this.zero ? [0, top / 2, top] : [-top, 0, top];
    this.svg.querySelector('.grid').innerHTML = ticks.map((v) =>
      `<line x1="${L}" x2="${w - R}" y1="${Y(v)}" y2="${Y(v)}" style="stroke:var(--line)"/><text x="${L - 6}" y="${Y(v) + 4}" text-anchor="end">${+v.toFixed(2)}</text>`).join('')
      + `<text x="${L}" y="${h - 4}">${SECONDS} s ago</text><text x="${w - R}" y="${h - 4}" text-anchor="end">now</text>`;
    const path = (k) => {
      let out = '', pen = false;
      for (const p of d) {
        if (p[k] == null) { pen = false; continue; }
        out += `${pen ? 'L' : 'M'}${X(p.t).toFixed(1)} ${Y(p[k]).toFixed(1)}`; pen = true;
      }
      return out;
    };
    this.svg.querySelector('.a').setAttribute('d', path(ka));
    this.svg.querySelector('.b').setAttribute('d', path(kb));
    const line = this.svg.querySelector('.x'), on = this.pointer !== null && d.length > 1;
    line.setAttribute('visibility', on ? 'visible' : 'hidden'); this.tip.hidden = !on;
    if (!on) return;
    const near = d.reduce((b, p) => (Math.abs(X(p.t) - this.pointer) < Math.abs(X(b.t) - this.pointer) ? p : b));
    const x = X(near.t), f = (v) => (v == null ? 'no sensor' : `${v.toFixed(this.digits)}${this.unit}`);
    for (const [k, v] of [['x1', x], ['x2', x], ['y1', T], ['y2', h - B]]) line.setAttribute(k, v);
    this.tip.textContent = `Chassis ${f(near[ka])}, deck ${f(near[kb])}`;
    const tw = this.tip.offsetWidth;
    this.tip.style.left = `${Math.min(Math.max(x - tw / 2, 0), w - tw)}px`;
  }
}
