// The serial line format of docs/03-telemetry-protocol.md.

export function checksum(text) {
  let cs = 0;
  for (let i = 0; i < text.length; i++) cs ^= text.charCodeAt(i);
  return (cs & 255).toString(16).toUpperCase().padStart(2, '0');
}
export const frame = (text) => `${text}*${checksum(text)}`;

const T_FIELDS = ['ms', 'deckRoll', 'deckPitch', 'chassisRoll', 'chassisPitch', 'deckVib', 'chassisVib',
  'actRoll', 'actPitch', 's', 'speed', 'nextId', 'nextDist', 'flags'];

/** Returns { type, ... } or null when the line is damaged or unknown. */
export function parseLine(raw) {
  const line = raw.trim(), star = line.lastIndexOf('*');
  if (star < 1 || checksum(line.slice(0, star)) !== line.slice(star + 1).toUpperCase()) return null;
  const [type, ...f] = line.slice(0, star).split(',');
  if (type === 'T') {
    const n = f.map(Number);
    if (n.length !== T_FIELDS.length || n.some((v) => !Number.isFinite(v))) return null;
    const t = { type: 'T' };
    T_FIELDS.forEach((k, i) => { t[k] = n[i]; });
    t.stabilise = !!(t.flags & 1); t.hasDeck = !!(t.flags & 2); t.hasChassis = !!(t.flags & 4);
    t.source = t.flags & 16 ? 'EXT' : t.flags & 8 ? 'SIM' : 'ENC';
    return t;
  }
  if (type === 'V') {
    const [ms, id, event, dist, eta] = f;
    if (f.length !== 5 || !['REQ', 'CLR'].includes(event)) return null;
    return { type: 'V', ms: +ms, id: +id, event, dist: +dist, eta: +eta };
  }
  if (type === 'I') return { type: 'I', text: f.join(' ') };
  return null;
}

/** Commands the app may pass on to the vehicle. Everything else is refused. */
const ALLOWED = [/^STAB,[01]$/, /^RUN,[01]$/, /^SRC,(ENC|SIM|EXT)$/, /^TRIG,\d{2,4}$/,
  /^RESET$/, /^CAL$/, /^PING$/, /^STAT$/, /^ROAD,[0-3]$/];
export const isAllowedCommand = (c) => typeof c === 'string' && ALLOWED.some((r) => r.test(c));
