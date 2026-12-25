// Draws the mock city, the route, the lights and the ambulance on any map provider.
import { CITY, ROUTE_POINTS, toLatLng } from '../core/city.js';

const NS = 'http://www.w3.org/2000/svg';
const svg = (cls, size, body) => {
  const e = document.createElementNS(NS, 'svg');
  e.setAttribute('viewBox', `0 0 ${size} ${size}`); e.setAttribute('class', cls); e.innerHTML = body;
  return e;
};
const pin = (text, cls = '') => {
  const d = document.createElement('div'); d.className = `pin ${cls}`; d.textContent = text; return d;
};
const LAMP = { R: '#dc3c3d', Y: '#fbb315', G: '#0aac23' };
const WORD = { R: 'red', Y: 'yellow', G: 'green' };

const COLOURS = {
  light: { land: '#e6e2d6', road: '#7d8490', line: '#ffffff', house: '#cfc6b2', shop: '#dcb79a', park: '#9fc58c', hospital: '#b9cdf2' },
  dark: { land: '#1a2740', road: '#46536d', line: '#93a0ba', house: '#2d3b57', shop: '#4a3d4c', park: '#23503f', hospital: '#2c4c8c' },
};

export class CityMap {
  constructor(provider) { this.p = provider; this.base = 'city'; this.origin = CITY.origin; }

  ll(x, y) { return toLatLng({ x, y }, this.origin); }
  rect(x, y, w, h) { return [this.ll(x, y), this.ll(x + w, y), this.ll(x + w, y + h), this.ll(x, y + h)]; }

  draw(origin = this.origin) {
    this.origin = origin;
    const { p } = this, c = CITY, w = c.roadWidth;
    const dark = getComputedStyle(document.documentElement).colorScheme === 'dark'
      || (!document.documentElement.dataset.theme && matchMedia('(prefers-color-scheme: dark)').matches);
    const col = COLOURS[dark ? 'dark' : 'light'];
    p.clear();
    if (this.base === 'city') {
      p.polygon(this.rect(0, 0, c.width, c.height), { fill: col.land });
      for (const [x, y, bw, bh, kind] of c.blocks) p.polygon(this.rect(x, y, bw, bh), { fill: col[kind] });
      for (const r of c.roads) {
        p.polygon(r.axis === 'EW' ? this.rect(0, r.at - w / 2, c.width, w) : this.rect(r.at - w / 2, 0, w, c.height), { fill: col.road });
      }
      for (const x of c.crossings) {                       // stop lines on all four arms
        const o = c.stopLineOffset;
        for (const s of [-1, 1]) {
          p.polyline([this.ll(x.x + s * o, x.y - w / 2), this.ll(x.x + s * o, x.y + w / 2)], { color: col.line, weight: 3 });
          p.polyline([this.ll(x.x - w / 2, x.y + s * o), this.ll(x.x + w / 2, x.y + s * o)], { color: col.line, weight: 3 });
        }
      }
    }
    p.polyline(ROUTE_POINTS.map((q) => this.ll(q.x, q.y)), { color: '#0a3d9c', weight: 9 });
    p.polyline(ROUTE_POINTS.map((q) => this.ll(q.x, q.y)), { color: '#ffe800', weight: 5 });
    p.marker(this.ll(c.pickup.x - 250, c.pickup.y), pin('Pickup'), 10);
    p.marker(this.ll(c.hospital.x - 90, c.hospital.y + 260), pin('Hospital', 'h'), 10);

    // Each signal shows both roads: the bars point along the road they control.
    this.sig = {};
    for (const x of c.crossings) {
      const e = svg('sig', 50, `<circle cx="25" cy="25" r="23" fill="#0c1b38" stroke="#fff" stroke-width="2"/>
        <path class="ew" d="M7 25h9M34 25h9" stroke-width="9" stroke-linecap="round"/>
        <path class="ns" d="M25 7v9M25 34v9" stroke-width="9" stroke-linecap="round"/>
        <text x="25" y="30" text-anchor="middle" fill="#fff" font-size="14" font-weight="600">${x.id}</text>`);
      e.setAttribute('role', 'img');
      p.marker(this.ll(x.x + 215, x.y - 225), e, 20);     // beside the junction, so the car never hides it
      this.sig[x.id] = e;
    }
    this.carEl = svg('car', 52, `<g class="r"><path d="M17 12q0-7 9-7t9 7v32q0 3-3 3H20q-3 0-3-3z" fill="#fff" stroke="#0c1b38" stroke-width="2"/>
      <path d="M20 15q6-4 12 0l-1 5H21z" fill="#0c1b38"/><path d="M18 27h16v5H18z" fill="#ffe800"/><path d="M18 32h16v4H18z" fill="#0a3d9c"/>
      <path d="M20 23h12" stroke="#257de0" stroke-width="3"/></g>`);
    this.car = p.marker(this.ll(c.pickup.x, c.pickup.y), this.carEl, 100);
    if (this.last) this.update(this.last);
  }
  update(state) {
    this.last = state;
    this.carEl.classList.toggle('quiet', !state.at);
    if (state.at) {
      this.car.move(this.ll(state.at.x, state.at.y));
      this.carEl.querySelector('.r').setAttribute('transform', `rotate(${state.at.heading.toFixed(1)} 26 26)`);
    }
    for (const l of state.lights) {
      const e = this.sig[l.id], key = l.EW + l.NS;
      if (e.dataset.k === key) continue;
      e.dataset.k = key;
      e.querySelector('.ew').setAttribute('stroke', LAMP[l.EW]);
      e.querySelector('.ns').setAttribute('stroke', LAMP[l.NS]);
      e.setAttribute('aria-label', `Crossing ${l.id}: east-west ${WORD[l.EW]}, north-south ${WORD[l.NS]}`);
    }
  }
  setBase(name) { this.base = name; this.p.setBase(name); this.draw(); }
  fit() { this.p.fit([this.ll(0, 0), this.ll(CITY.width, CITY.height)]); }
}
