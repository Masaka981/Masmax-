// Data-flow view: vehicle -> edge server -> traffic signal, animated by real messages.
const NS = 'http://www.w3.org/2000/svg';
const BOXES = [['Ambulance', 'v'], ['Edge server', 'e'], ['Traffic signal', 'l']];
// hop -> [from box, to box, lane, label]
const HOPS = {
  request: [0, 1, 0, '1. Asks for green'], command: [1, 2, 0, '2. Sets priority'],
  granted: [2, 0, 1, '3. Reports the light is green'],
};
const wide = () => {
  const x = [10, 380, 750], w = 240;
  return `<svg class="wide" viewBox="0 0 1000 190">
  <g data-hop="request"><path class="wire" d="M250 60H372" marker-end="url(#ah)"/><circle class="dot" r="9"/><text class="s" x="313" y="44" text-anchor="middle">Asks for green</text></g>
  <g data-hop="command"><path class="wire" d="M620 60H742" marker-end="url(#ah)"/><circle class="dot" r="9"/><text class="s" x="683" y="44" text-anchor="middle">Sets priority</text></g>
  <g data-hop="granted"><path class="wire" d="M870 112V152H130V120" marker-end="url(#ah)"/><circle class="dot" r="9"/><text class="s" x="500" y="176" text-anchor="middle">Light state goes back to the vehicle through the server</text></g>
  ${BOXES.map(([n, id], i) => `<rect class="box" x="${x[i]}" y="14" width="${w}" height="98" rx="8"/><text x="${x[i] + 16}" y="44">${n}</text><text class="s" data-i="${id}1" x="${x[i] + 16}" y="70"></text><text class="s" data-i="${id}2" x="${x[i] + 16}" y="94"></text>`).join('')}
  <defs><marker id="ah" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="9" markerHeight="9" markerUnits="userSpaceOnUse" orient="auto"><path d="M0 0L10 5L0 10z" style="fill:var(--ink)"/></marker></defs></svg>`;
};
const tall = () => {
  const y = [6, 156, 306];
  return `<svg class="tall" viewBox="0 0 360 410">
  <g data-hop="request"><path class="wire" d="M110 104V148" marker-end="url(#av)"/><circle class="dot" r="8"/><text class="s" x="124" y="134">Asks for green</text></g>
  <g data-hop="command"><path class="wire" d="M110 254V298" marker-end="url(#av)"/><circle class="dot" r="8"/><text class="s" x="124" y="284">Sets priority</text></g>
  <g data-hop="granted"><path class="wire" d="M280 355H330V55H288" marker-end="url(#av)"/><circle class="dot" r="8"/><text class="s" x="346" y="205" text-anchor="middle" transform="rotate(90 346 205)">Light state returns</text></g>
  ${BOXES.map(([n, id], i) => `<rect class="box" x="4" y="${y[i]}" width="276" height="98" rx="8"/><text x="18" y="${y[i] + 30}">${n}</text><text class="s" data-i="${id}1" x="18" y="${y[i] + 56}"></text><text class="s" data-i="${id}2" x="18" y="${y[i] + 80}"></text>`).join('')}
  <defs><marker id="av" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="9" markerHeight="9" markerUnits="userSpaceOnUse" orient="auto"><path d="M0 0L10 5L0 10z" style="fill:var(--ink)"/></marker></defs></svg>`;
};
const WORD = { R: 'red', Y: 'yellow', G: 'green' };

export class FlowView {
  constructor(el, log) {
    this.el = el; this.log = log; this.seen = -1;
    el.innerHTML = wide() + tall();
    this.still = matchMedia('(prefers-reduced-motion: reduce)');
  }
  #text(id, value) { for (const t of this.el.querySelectorAll(`[data-i="${id}"]`)) if (t.textContent !== value) t.textContent = value; }
  #pulse(hop) {
    for (const g of this.el.querySelectorAll(`[data-hop="${hop}"]`)) {
      g.classList.add('hot'); clearTimeout(g.timer); g.timer = setTimeout(() => g.classList.remove('hot'), 1200);
      const path = g.querySelector('path'), dot = g.querySelector('.dot');
      if (this.still.matches || !path.getClientRects().length) continue;
      const len = path.getTotalLength(), t0 = performance.now(), ms = hop === 'granted' ? 1100 : 700;
      cancelAnimationFrame(g.raf);
      const step = (now) => {
        const k = Math.min(Math.max((now - t0) / ms, 0), 1), p = path.getPointAtLength(len * k);
        dot.setAttribute('cx', p.x); dot.setAttribute('cy', p.y); dot.style.opacity = k < 1 ? 1 : 0;
        if (k < 1) g.raf = requestAnimationFrame(step);
      };
      g.raf = requestAnimationFrame(step);
    }
  }
  update(st, link) {
    const v = st.vehicle, active = st.lights.filter((l) => l.priority);
    this.#text('v1', st.s === null ? 'No position yet' : st.next ? `${Math.round(st.next.dist)} mm to crossing ${st.next.id}` : 'Past the last crossing');
    this.#text('v2', v ? 'Sends 20 readings a second' : st.phone ? 'Position from the phone' : 'Not connected');
    this.#text('e1', link);
    this.#text('e2', !st.priorityOn ? 'Priority is switched off' : active.length ? `Priority at ${active.map((l) => l.id).join(' and ')}` : 'No priority requested');
    const show = active[0] ?? st.lights.find((l) => l.id === st.next?.id) ?? st.lights.at(-1);
    this.#text('l1', `Crossing ${show.id}${show.granted ? ': held for us' : show.priority ? ': changing' : ''}`);
    this.#text('l2', `E-W ${WORD[show.EW]}, N-S ${WORD[show.NS]}`);

    const fresh = st.log.filter((e) => e.n > this.seen);
    if (st.log.length && st.log.at(-1).n < this.seen) { this.seen = -1; return; }   // source changed
    if (!fresh.length && this.log.childElementCount) return;
    if (this.seen >= 0) fresh.forEach((e, i) => { if (HOPS[e.hop]) setTimeout(() => this.#pulse(e.hop), i * 350); });
    this.seen = st.log.at(-1)?.n ?? 0;
    this.log.replaceChildren(...(st.log.length ? st.log.slice(-6).reverse() : [{ t: st.time, text: 'Waiting for the first message' }]).map((e) => {
      const li = document.createElement('li'), t = document.createElement('time'), s = document.createElement('span');
      t.textContent = `${e.t.toFixed(1)} s`; s.textContent = e.text; li.append(t, s); return li;
    }));
  }
}
