// PORT-CRANE mechanical assembly scene (three.js r149, Z up, millimetres).
// Printed parts come from mechanical/build/asm/*.stl (drawn in assembly
// frames by cad/parts.scad); bought parts are modelled here from catalogue
// dimensions. Driven by render_mech.js (Playwright).
{
const W = window.W || 1600, H = window.H || 1000;
THREE.ColorManagement.legacyMode = false;
const renderer = new THREE.WebGLRenderer({antialias: true, preserveDrawingBuffer: true});
renderer.setSize(W, H); renderer.outputEncoding = THREE.sRGBEncoding;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
document.getElementById('stage').appendChild(renderer.domElement);
const scene = new THREE.Scene(); scene.background = new THREE.Color('#e4e9ec');
const camera = new THREE.PerspectiveCamera(30, W / H, 2, 20000); camera.up.set(0, 0, 1);
scene.add(new THREE.HemisphereLight('#ffffff', '#7d776c', 0.65));
const key = new THREE.DirectionalLight('#fff4e6', 1.15); key.position.set(-700, -1100, 1700); key.castShadow = true;
key.shadow.mapSize.set(4096, 4096); key.shadow.bias = -0.0004;
Object.assign(key.shadow.camera, {left: -800, right: 800, top: 800, bottom: -800, near: 100, far: 4000});
key.target.position.set(300, 250, 250); scene.add(key, key.target);
const fill = new THREE.DirectionalLight('#dde8ff', 0.5); fill.position.set(1300, 800, 500); scene.add(fill);
const rim = new THREE.DirectionalLight('#ffffff', 0.3); rim.position.set(300, 1500, 900); scene.add(rim);

const P = window.MP;
const M = (c, o = {}) => new THREE.MeshStandardMaterial(Object.assign({color: c, roughness: 0.6, metalness: 0}, o));
const MAT = {
  print: M('#f0a81c', {roughness: 0.42, side: THREE.DoubleSide}), print2: M('#2f80d0', {roughness: 0.42, side: THREE.DoubleSide}), alu: M('#c3cacf', {metalness: 0.7, roughness: 0.35}),
  motor: M('#25282c', {metalness: 0.3, roughness: 0.45}), cap: M('#a3abb1', {metalness: 0.8, roughness: 0.3}), steel: M('#bcc3c9', {metalness: 0.85, roughness: 0.28}),
  dark: M('#555b61', {metalness: 0.6, roughness: 0.4}), brass: M('#c99a37', {metalness: 0.85, roughness: 0.3}), belt: M('#1d1e20', {roughness: 0.75}),
  rope: M('#f4efe0', {roughness: 0.85}), wheel: M('#2c2f33', {roughness: 0.45}), magnet: M('#9b2a22', {metalness: 0.5, roughness: 0.4}),
  wood: M('#c8a477', {roughness: 0.85}), deck: M('#9ea5aa', {roughness: 0.95}), sw: M('#141414', {roughness: 0.35}),
  box: M('#d4482c', {roughness: 0.55, side: THREE.DoubleSide}), box2: M('#2c7a4b', {roughness: 0.55, side: THREE.DoubleSide}), box3: M('#2a5fa8', {roughness: 0.55, side: THREE.DoubleSide}),
  ghost: M('#f0a81c', {transparent: true, opacity: 0.16, depthWrite: false}), magOn: M('#ff4a30', {emissive: '#ff2a00', emissiveIntensity: 0.7})
};
const V = (x, y, z) => new THREE.Vector3(x, y, z);
function mesh(geo, mat, parent) { const m = new THREE.Mesh(geo, mat); m.castShadow = m.receiveShadow = true; if (parent) parent.add(m); return m; }
function grp(parent, x = 0, y = 0, z = 0) { const g = new THREE.Group(); g.position.set(x, y, z); if (parent) parent.add(g); return g; }
// point local +Z of obj along `axis`
function aim(obj, axis) { obj.quaternion.setFromUnitVectors(V(0, 0, 1), axis.clone().normalize()); return obj; }
function cyl(r, h, mat, parent, seg = 40) { const m = mesh(new THREE.CylinderGeometry(r, r, h, seg), mat, parent); m.rotation.x = Math.PI / 2; return m; } // axis Z
// cylinder inside its own group, so the group can be aimed
function rod(r, h, mat, parent, pos, axis, seg = 12) { const g = grp(parent, ...pos); aim(g, axis); cyl(r, h, mat, g, seg); return g; }
// orient a group so its local x,y,z axes point along a,b,c
function basis(obj, a, b, c) { obj.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(a, b, c)); return obj; }
const NAMED = {}; const reg = (n, o) => ((NAMED[n] = NAMED[n] || []).push(o), o);

// ---------- printed parts (STL) ----------
const stl = {};
window.addSTL = (name, arr) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(arr, 3)); g.computeVertexNormals(); stl[name] = g; };
for (const [n, a] of Object.entries(window.STLS || {})) window.addSTL(n, a);
function part(name, parent, mat = MAT.print) { const m = mesh(stl[name], mat, parent); return reg(name, m); }

// ---------- V-slot extrusion ----------
const profCache = {};
function profile(w, h) {
  const s = new THREE.Shape(), pts = [];
  const edge = (ax, ay, dx, dy, nx, ny, L) => {
    for (let i = 0; i < L / 20; i++) {
      const c = i * 20 + 10, p = (u, d) => pts.push([ax + dx * u + nx * d, ay + dy * u + ny * d]);
      p(i * 20, 0); p(c - 4.6, 0); p(c - 3.1, 1.6); p(c - 5.5, 3.2); p(c - 5.5, 5.8); p(c + 5.5, 5.8); p(c + 5.5, 3.2); p(c + 3.1, 1.6); p(c + 4.6, 0);
    }
  };
  edge(-w / 2, -h / 2, 1, 0, 0, 1, w); edge(w / 2, -h / 2, 0, 1, -1, 0, h); edge(w / 2, h / 2, -1, 0, 0, -1, w); edge(-w / 2, h / 2, 0, -1, 1, 0, h);
  s.moveTo(...pts[0]); for (const p of pts.slice(1)) s.lineTo(...p);
  for (let i = 0; i < w / 20; i++) for (let j = 0; j < h / 20; j++) { const c = new THREE.Path(); c.absarc(-w / 2 + 10 + i * 20, -h / 2 + 10 + j * 20, 2.1, 0, Math.PI * 2, true); s.holes.push(c); }
  return s;
}
// extrusion from `start` along `ax` for `len`; profile width w along `wAx`
function ext(w, h, len, start, ax, wAx, parent, mat = MAT.alu) {
  const k = w + 'x' + h; profCache[k] = profCache[k] || profile(w, h);
  const g = new THREE.ExtrudeGeometry(profCache[k], {depth: len, bevelEnabled: false, curveSegments: 8});
  const m = mesh(g, mat, parent); const z = ax.clone().normalize(), x = wAx.clone().normalize(), y = new THREE.Vector3().crossVectors(z, x);
  m.matrixAutoUpdate = false; m.matrix.makeBasis(x, y, z).setPosition(start); return m;
}
const X = V(1, 0, 0), Y = V(0, 1, 0), Z = V(0, 0, 1);

// ---------- bought parts ----------
function nema17(parent, label) {            // face at z=0, body toward -z, shaft +z
  const g = grp(parent), n = P.NEMA;
  mesh(new THREE.BoxGeometry(n - 1, n - 1, 34), MAT.motor, g).position.z = -20;
  for (const z of [-1.5, -38.5]) mesh(new THREE.BoxGeometry(n, n, 3), MAT.cap, g).position.z = z;
  cyl(11, 2, MAT.cap, g).position.z = 1;
  cyl(2.5, 24, MAT.steel, g, 20).position.z = 12;
  for (const sx of [-1, 1]) for (const sy of [-1, 1]) cyl(2.7, 1.5, MAT.dark, g, 12).position.set(sx * 15.5, sy * 15.5, 0.6);
  mesh(new THREE.BoxGeometry(16, 6, 8), M('#ececec'), g).position.set(0, -n / 2 - 3, -33);
  if (label) reg(label, g);
  return g;
}
function gt2pulley(parent) {                // axis z, teeth centred at z=0, hub toward +z
  const g = grp(parent), pr = P.PULLEY_PR;
  cyl(pr - 0.45, 7, MAT.steel, g, 20);
  for (const z of [-4, 4]) cyl(P.PULLEY_FL / 2 - 0.5, 1, MAT.steel, g).position.z = z;
  cyl(6.5, P.PULLEY_HUB, MAT.steel, g).position.z = 4.5 + P.PULLEY_HUB / 2;
  const sc = mesh(new THREE.BoxGeometry(3, 2.6, 2.6), MAT.dark, g); sc.position.set(5.6, 0, 4.5 + P.PULLEY_HUB / 2);
  for (let i = 0; i < 20; i++) { const a = i / 20 * Math.PI * 2, k = mesh(new THREE.BoxGeometry(1.0, 1.3, 7), MAT.steel, g); k.position.set(Math.cos(a) * (pr - 0.35), Math.sin(a) * (pr - 0.35), 0); k.rotation.z = a; }
  return g;
}
function idler(parent) {                    // axis z, centred
  const g = grp(parent); cyl(P.IDLER_PR - 0.7, 7, MAT.steel, g);
  for (const z of [-4, 4]) cyl(P.IDLER_FL / 2 - 0.5, 1, MAT.steel, g).position.z = z;
  cyl(1.6, 16, MAT.dark, g, 10);
  for (const z of [-4.7, 4.7]) mesh(new THREE.BoxGeometry(6, 1.2, 0.6), M('#e0e0e0'), g).position.set(4.5, 0, z);   // index marks
  return g;
}
function vwheel(parent) {                   // axis z, centred; mini V-wheel on 625 bearings
  const pts = [[2.6, -4.4], [6.4, -4.4], [7.0, -2.2], [7.615, 0], [7.0, 2.2], [6.4, 4.4], [2.6, 4.4]].map(p => new THREE.Vector2(p[0], p[1]));
  const g = grp(parent), w = mesh(new THREE.LatheGeometry(pts, 40), MAT.wheel, g); w.rotation.x = Math.PI / 2;
  cyl(4.2, 9.0, MAT.steel, g); cyl(1.6, 12, MAT.dark, g, 10);
  for (const z of [-4.5, 4.5]) mesh(new THREE.BoxGeometry(3.2, 0.9, 0.6), M('#e0e0e0'), g).position.set(5.0, 0, z);
  return g;
}
function bearing608(parent) { const g = grp(parent); cyl(11, 7, MAT.steel, g); cyl(7, 7.2, M('#2d3237'), g); return g; }
function worm(parent) {                     // axis x, centred; single start, module 1
  const g = grp(parent), L = P.WORM_L, lead = Math.PI;
  const core = mesh(new THREE.CylinderGeometry(4.8, 4.8, L, 24), MAT.steel, g); core.rotation.z = Math.PI / 2;
  const pts = []; for (let i = 0; i <= 240; i++) { const x = -L / 2 + 0.6 + i / 240 * (L - 1.2), a = x / lead * Math.PI * 2; pts.push(V(x, Math.cos(a) * 5.7, Math.sin(a) * 5.7)); }
  mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 480, 1.3, 8), MAT.steel, g);
  const hub = mesh(new THREE.CylinderGeometry(5.5, 5.5, 5, 20), MAT.steel, g); hub.rotation.z = Math.PI / 2; hub.position.x = -L / 2 - 2.5;
  return g;
}
function wormwheel(parent) {                // axis z, centred, hub toward -z
  const s = new THREE.Shape(), n = 20, ro = P.WHEEL_OD / 2, ri = P.WHEEL_PD / 2 - 1.25;
  for (let i = 0; i < n * 4; i++) { const a = i / (n * 4) * Math.PI * 2, r = (i % 4 === 1 || i % 4 === 2) ? ro : ri; i ? s.lineTo(Math.cos(a) * r, Math.sin(a) * r) : s.moveTo(Math.cos(a) * r, Math.sin(a) * r); }
  const h = new THREE.Path(); h.absarc(0, 0, 4, 0, Math.PI * 2, true); s.holes.push(h);
  const g = grp(parent); mesh(new THREE.ExtrudeGeometry(s, {depth: P.WHEEL_W, bevelEnabled: false}), MAT.brass, g).position.z = -P.WHEEL_W / 2;
  cyl(7, 7, MAT.brass, g).position.z = -P.WHEEL_W / 2 - 3.5;
  return g;
}
function kw12(parent, drop = 6) {           // body centred (20 x 6.4 x 10); roller lever hangs to -z
  const g = grp(parent); mesh(new THREE.BoxGeometry(20, 6.4, 10), MAT.sw, g);
  for (const x of [-7, 0, 7]) mesh(new THREE.BoxGeometry(0.6, 3, 4), MAT.brass, g).position.set(x, 0, 6.5);
  const lev = mesh(new THREE.BoxGeometry(17, 3.6, 0.4), MAT.steel, g); lev.position.set(1.5, 0, -5 - drop / 2); lev.rotation.y = Math.atan2(drop, 17);
  const r = cyl(2.4, 3.2, M('#dddddd'), g, 16); r.rotation.set(Math.PI / 2, 0, 0); r.position.set(9.5, 0, -5 - drop - 1.2);
  return g;
}

// ---------- belt / rope path solver (2D) ----------
// nodes: [{p:[u,v]} | {c:[u,v], r, s}] ; s=+1 wraps counter-clockwise, -1 clockwise.
function pathPts(nodes) {
  const R = n => (n.p ? 0 : n.r * n.s), C = n => n.p || n.c, tang = [];
  for (let i = 0; i < nodes.length - 1; i++) {
    const a = nodes[i], b = nodes[i + 1], ca = C(a), cb = C(b), dx = cb[0] - ca[0], dy = cb[1] - ca[1], d = Math.hypot(dx, dy);
    const th = Math.atan2(dy, dx) - Math.asin((R(b) - R(a)) / d), L = [-Math.sin(th), Math.cos(th)];
    tang.push([[ca[0] - R(a) * L[0], ca[1] - R(a) * L[1]], [cb[0] - R(b) * L[0], cb[1] - R(b) * L[1]]]);
  }
  const out = [tang[0][0]];
  for (let i = 1; i < nodes.length - 1; i++) {
    const n = nodes[i], p0 = tang[i - 1][1], p1 = tang[i][0];
    let a0 = Math.atan2(p0[1] - n.c[1], p0[0] - n.c[0]), a1 = Math.atan2(p1[1] - n.c[1], p1[0] - n.c[0]);
    if (n.s > 0) { while (a1 < a0) a1 += 2 * Math.PI; } else { while (a1 > a0) a1 -= 2 * Math.PI; }
    const k = Math.max(2, Math.ceil(Math.abs(a1 - a0) / 0.12));
    for (let j = 0; j <= k; j++) { const a = a0 + (a1 - a0) * j / k; out.push([n.c[0] + n.r * Math.cos(a), n.c[1] + n.r * Math.sin(a)]); }
  }
  out.push(tang[tang.length - 1][1]);
  return out;
}
function belt(pts3, wAx, parent) {
  const g = grp(parent);
  for (let i = 0; i < pts3.length - 1; i++) {
    const a = pts3[i], b = pts3[i + 1], len = a.distanceTo(b); if (len < 1e-3) continue;
    const m = mesh(new THREE.BoxGeometry(len + 0.15, P.GT2_T, P.GT2_W), MAT.belt, g);
    const d = b.clone().sub(a).normalize(), w = wAx.clone().normalize(), n = new THREE.Vector3().crossVectors(w, d);
    m.matrixAutoUpdate = false; m.matrix.makeBasis(d, n, w).setPosition(a.clone().add(b).multiplyScalar(0.5));
  }
  return g;
}
function rope(pts3, parent, r = 0.6) {
  const g = grp(parent);
  for (let i = 0; i < pts3.length - 1; i++) {
    const a = pts3[i], b = pts3[i + 1], len = a.distanceTo(b); if (len < 1e-3) continue;
    const m = mesh(new THREE.CylinderGeometry(r, r, len + 0.3, 6), MAT.rope, g); m.position.copy(a).add(b).multiplyScalar(0.5);
    m.quaternion.setFromUnitVectors(Y, b.clone().sub(a).normalize());
  }
  return g;
}

// =================================================================
//  Crane
// =================================================================
const S = {g: 227, t: 321, h: 300, mag: true, carry: true, hTop: 385};
const world = grp(scene); let crane, trolley, spreader, dyn; const rot = {};
const BZ = P.BOOM_Z, RAIL_Y0 = -190, RAIL_Y1 = 690, LEG_TOP = 550;

function buildQuay() {
  // world X = firmware t + 21 (trolley home trip), world Y = firmware g - 23 (gantry home trip)
  reg('base', mesh(new THREE.BoxGeometry(1030, 1020, 18), MAT.wood, world)).position.set(285, 250, 9);
  reg('base', mesh(new THREE.BoxGeometry(760, 1000, 22), MAT.deck, world)).position.set(150, 250, 29);
  reg('base', mesh(new THREE.BoxGeometry(270, 1020, 4), M('#3f7fa8', {roughness: 0.3, metalness: 0.1}), world)).position.set(665, 250, 20);
  for (const rx of P.RAIL_X) {
    reg('rails', ext(20, 20, RAIL_Y1 - RAIL_Y0, V(rx, RAIL_Y0, P.DECK_Z + 10), Y, X, world));
    part('rail_belt_clamp', grp(world, rx, RAIL_Y1, P.DECK_Z + 20));
    const c0 = grp(world, rx, RAIL_Y0, P.DECK_Z + 20); c0.scale.y = -1; part('rail_belt_clamp', c0);
  }
  reg('ship', mesh(new THREE.BoxGeometry(170, 480, 18), M('#7d2a22', {roughness: 0.7}), world)).position.set(630, 230, 31);
  // electronics
  const tr = grp(world, -150, 560, 18); part('electronics_tray', tr, MAT.print2);
  mesh(new THREE.BoxGeometry(68.6, 53.3, 1.6), M('#1f6f9b'), tr).position.set(34.3, 26.6, 9.8);
  mesh(new THREE.BoxGeometry(60, 52, 1.6), M('#b8322a'), tr).position.set(34, 26.6, 22);
  for (let i = 0; i < 4; i++) mesh(new THREE.BoxGeometry(15.2, 20.3, 9), M('#2f6f3e'), tr).position.set(8 + i * 15.5, 34, 28);
  const stop = grp(world, -70, 640, 18); mesh(new THREE.BoxGeometry(70, 70, 30), M('#f2cf3b'), stop).position.z = 15; cyl(15, 12, M('#dd2016'), stop).position.z = 36;
  const C = [MAT.box, MAT.box2, MAT.box3], bays = [77, 227, 377], slots = [51, 91, 271, 321, 371, 571, 611, 651, 691];
  const yard = [[0,0,0,0,0,2,3,1,2],[0,0,1,0,0,3,2,4,1],[0,0,0,0,0,1,2,2,3]]; let k = 0;
  yard.forEach((row, b) => row.forEach((n, i) => { for (let l = 0; l < n; l++) { const m = reg('yard', part('container40', grp(world, slots[i], bays[b], P.DECK_Z + l * 30), b === 1 && i === 2 ? (k++, MAT.box) : C[k++ % 3])); reg(`yard_${b}_${i}_${l}`, m); } }));
}

function buildCrane() {
  crane = grp(world, 0, S.g, 0);
  rot.gpulley = []; rot.gidler = []; rot.gwheels = [];
  for (const rx of P.RAIL_X) {
    const rail = grp(crane, rx, 0, P.DECK_Z + 20);
    for (const y of [-P.LEG_Y, P.LEG_Y]) {
      const b = grp(rail, 0, y, 0); part('bogie', b);
      if (rx === P.RAIL_X[0] && y < 0) {   // gantry home switch on the land-side, -Y bogie (lever toward -Y)
        const sg = grp(b, 10.25 + 5 + 3.2, P.GSW_Y, P.GSW_Z[0] + 4.75); basis(sg, Z, X, Y); reg('gantry_switch', kw12(sg, 3));
      }
      for (const sx of [-1, 1]) for (const sy of [-25, 25]) {
        rot.gwheels.push([vwheel(grp(b, sx * P.VW_SPAN_20 / 2, sy, -10)), sx]);
        reg('bolts', rod(2.4, 30, MAT.dark, b, [sx * P.VW_SPAN_20 / 2, sy, 1], Z, 10));
        rod(3.3, 6.6, sx < 0 ? MAT.steel : MAT.brass, b, [sx * P.VW_SPAN_20 / 2, sy, -2.3], Z, 16);
      }
    }
    reg('sill', ext(20, 20, 2 * P.LEG_Y + 40, V(0, -P.LEG_Y - 20, 17), Y, X, rail));
    part('omega_mount', rail);
    aim(nema17(grp(rail, P.G_PULLEY_X, 0, P.G_PLATE_Z + 3), 'gantry_motor'), V(0, 0, -1));
    rot.gpulley.push(gt2pulley(grp(rail, P.G_PULLEY_X, 0, P.G_BELT_Z)));
    for (const y of [-P.G_IDLER_Y, P.G_IDLER_Y]) rot.gidler.push(idler(grp(rail, P.G_IDLER_X, y, P.G_BELT_Z)));
    for (const y of [-P.LEG_Y, P.LEG_Y]) reg('legs', ext(20, 20, LEG_TOP - (P.DECK_Z + 47), V(rx, y, P.DECK_Z + 47), Z, X, crane));
    reg('portal', ext(20, 20, 2 * P.LEG_Y + 40, V(rx, -P.LEG_Y - 20, LEG_TOP + 10), Y, X, crane));
    part('boom_hanger', grp(crane, rx, 0, BZ));
  }
  for (const y of [-P.LEG_Y, P.LEG_Y]) reg('portal', ext(20, 20, 280, V(210, y, 160), X, Y, crane));
  reg('boom', ext(20, 40, P.BOOM_X1 - P.BOOM_X0, V(P.BOOM_X0, 0, BZ), X, Y, crane));

  // --- boom root: hoist and trolley drive ---
  const root = grp(crane, 0, 0, BZ);
  part('hoist_frame', root); part('trolley_motor_mount', root); part('boom_tip_bracket', root);
  rot.drum = grp(root, P.HOIST_X, 0, P.DRUM_Z); part('hoist_drum', rot.drum, MAT.print2);
  rod(4, 124, MAT.steel, root, [P.HOIST_X, 6, P.DRUM_Z], Y, 20);
  for (const y of [P.HF_CHEEK + 3.5, -P.HF_CHEEK - 3.5]) aim(bearing608(grp(root, P.HOIST_X, y, P.DRUM_Z)), Y);
  const wwG = grp(root, P.HOIST_X, P.WORM_Y, P.DRUM_Z); aim(wwG, V(0, -1, 0)); rot.wwheel = wormwheel(wwG);
  rot.worm = worm(grp(root, P.HOIST_X, P.WORM_Y, P.WORM_Z));
  aim(nema17(grp(root, P.MOTOR_FACE_X, P.WORM_Y, P.WORM_Z), 'hoist_motor'), X);
  const y1 = P.BELT_Y_TROLLEY + P.PULLEY_TEETH / 2 + 3;
  aim(nema17(grp(root, P.T_PULLEY_X, y1 + 6, P.T_PULLEY_Z), 'trolley_motor'), V(0, -1, 0));
  const tpG = grp(root, P.T_PULLEY_X, P.BELT_Y_TROLLEY, P.T_PULLEY_Z); aim(tpG, Y); rot.tpulley = gt2pulley(tpG);
  const tiG = grp(root, P.TIP_IDLER_X, P.BELT_Y_TROLLEY, P.TIP_IDLER_Z); aim(tiG, Y); rot.tidler = idler(tiG);
  // --- trolley ---
  trolley = grp(crane, S.t, 0, BZ);
  part('trolley_plate', trolley); part('trolley_yoke', trolley);
  const tsg = grp(trolley, P.TSW_X, P.TP_Y0 + 6 + 3.2, P.TSW_Z[0] + 4.75); basis(tsg, Z, V(0, -1, 0), X); reg('trolley_switch', kw12(tsg, 3));
  rot.twheels = [];
  for (const x of [-25, 25]) for (const z of [-P.WZ, P.WZ]) {
    const wg = grp(trolley, x, 0, z); aim(wg, Y); rot.twheels.push(vwheel(wg));
    reg('bolts', rod(2.4, 30, MAT.dark, trolley, [x, 9, z], Y, 10));
    rod(3.3, 6.6, z > 0 ? MAT.steel : MAT.brass, trolley, [x, 7.7, z], Y, 16);
  }
  rot.tsheaves = [];
  for (const x of [-P.SHEAVE_X, P.SHEAVE_X]) {
    for (const y of [-P.ROPE_Y, P.ROPE_Y]) { const s = grp(trolley, x, y, P.SHEAVE_AXLE_Z); part('rope_sheave', s, MAT.print2); rot.tsheaves.push([s, x]); }
    rod(1.5, 80, MAT.dark, trolley, [x, 0, P.SHEAVE_AXLE_Z], Y, 10);
  }
  reg('hoist_switch', kw12(grp(trolley, 0, P.STRIKER_Y, -51), 5));

  // --- spreader ---
  spreader = grp(crane, S.t, 0, S.h);
  part('spreader', spreader);
  for (const sx of [1, -1]) for (const sy of [1, -1]) { const c = grp(spreader); c.scale.set(sx, sy, 1); part('spreader_guide', c); }
  rot.ssheaves = [];
  for (const y of [-P.ROPE_Y, P.ROPE_Y]) { const s = grp(spreader, 0, y, P.SP_AXLE_Z); part('spreader_sheave', s, MAT.print2); rot.ssheaves.push(s); }
  rod(1.5, 80, MAT.dark, spreader, [0, 0, P.SP_AXLE_Z], Y, 10);
  rot.magnet = cyl(P.MAG_D / 2, P.MAG_H, MAT.magnet, spreader); rot.magnet.position.z = P.MAG_H / 2 + 0.3;
  const lsg = grp(spreader, 0, 50, 10); lsg.rotation.z = Math.PI / 2; reg('landed_switch', kw12(lsg, 7));
  rot.box = grp(spreader, 0, 0, -30); part('container40', rot.box, MAT.box);
  dyn = grp(world);
}

function update() {
  while (dyn.children.length) { const c = dyn.children.pop(); c.traverse(o => o.geometry && o.geometry.dispose()); }
  crane.position.y = S.g; trolley.position.x = S.t; spreader.position.set(S.t, 0, S.h);
  rot.box.visible = !!S.carry; rot.magnet.material = S.mag ? MAT.magOn : MAT.magnet;
  const g = S.g, t = S.t, h = S.h;
  // gantry: belt fixed at both rail ends, omega loop around 2 idlers + the motor pulley
  for (const rx of P.RAIL_X) {
    const bx = rx + P.G_BELT_X, z = P.DECK_Z + 20 + P.G_BELT_Z;
    const pts = pathPts([{p: [bx, RAIL_Y0 + 7]}, {c: [rx + P.G_IDLER_X, g - P.G_IDLER_Y], r: P.IDLER_PR, s: 1},
      {c: [rx + P.G_PULLEY_X, g], r: P.PULLEY_PR, s: -1}, {c: [rx + P.G_IDLER_X, g + P.G_IDLER_Y], r: P.IDLER_PR, s: 1}, {p: [bx, RAIL_Y1 + 7]}]);
    reg('gbelt', belt(pts.map(p => V(p[0], p[1], z)), Z, dyn));
  }
  // trolley: both belt ends clamped on the trolley
  const by = g + P.BELT_Y_TROLLEY, bz = BZ + P.BELT_Z_T;
  const tp = pathPts([{p: [t - 38, bz]}, {c: [P.T_PULLEY_X, BZ + P.T_PULLEY_Z], r: P.PULLEY_PR, s: -1}, {c: [P.TIP_IDLER_X, BZ + P.TIP_IDLER_Z], r: P.IDLER_PR, s: -1}, {p: [t + 38, bz]}]);
  belt(tp.map(p => V(p[0], by, p[1])), Y, dyn);
  // hoist ropes: drum -> trolley sheave A -> spreader sheave -> trolley sheave B -> dead end at the boom tip
  const az = BZ + P.SHEAVE_AXLE_Z, sz = h + P.SP_AXLE_Z;
  for (const y of [-P.ROPE_Y, P.ROPE_Y]) {
    const rp = pathPts([{p: [P.HOIST_X, BZ + P.ROPE_Z]}, {c: [t - P.SHEAVE_X, az], r: P.TSHEAVE_PR, s: -1}, {c: [t, sz], r: P.SSHEAVE_PR, s: 1},
      {c: [t + P.SHEAVE_X, az], r: P.TSHEAVE_PR, s: -1}, {p: [P.BOOM_X1 + 9, BZ + P.ROPE_Z]}]);
    rope(rp.map(p => V(p[0], g + y, p[1])), dyn);
    const turns = (S.hTop + 60 - h) * 2 / (2 * Math.PI * P.DRUM_PR);
    const wg = grp(dyn, P.HOIST_X, g + y, BZ + P.DRUM_Z); aim(wg, Y); cyl(P.DRUM_PR + 0.15, Math.min(16, 1 + turns * 0.6), MAT.rope, wg, 32);
  }
  // rotations follow the motion
  rot.gpulley.forEach(p => p.rotation.z = g / P.PULLEY_PR);
  rot.gidler.forEach(p => p.rotation.z = -g / P.IDLER_PR);
  rot.gwheels.forEach(([w, sx]) => w.rotation.z = sx * g / 7.6);
  rot.twheels.forEach((w, i) => w.rotation.z = (i % 2 ? 1 : -1) * t / 7.6);
  rot.tpulley.rotation.z = t / P.PULLEY_PR; rot.tidler.rotation.z = t / P.IDLER_PR;
  const paid = 2 * (S.hTop - h), drumA = paid / P.DRUM_PR;
  rot.drum.rotation.y = -drumA; rot.wwheel.rotation.z = drumA; rot.worm.rotation.x = drumA * 20;
  rot.tsheaves.forEach(([s, x]) => s.rotation.y = x < 0 ? (paid + t) / P.TSHEAVE_PR : t / P.TSHEAVE_PR);
  rot.ssheaves.forEach(s => s.rotation.y = -((S.hTop - h) + t) / P.SSHEAVE_PR);
}


// ---------- single printed part, in its print orientation (for the part sheets) ----------
const solo = new THREE.Scene(); solo.background = new THREE.Color('#f3f5f7');
solo.add(new THREE.HemisphereLight('#ffffff', '#8b8478', 0.75));
const sk = new THREE.DirectionalLight('#fff6ea', 1.0); sk.position.set(-300, -500, 900); sk.castShadow = true; sk.shadow.mapSize.set(2048, 2048);
Object.assign(sk.shadow.camera, {left: -150, right: 150, top: 150, bottom: -150, near: 10, far: 3000}); solo.add(sk, sk.target);
const sf = new THREE.DirectionalLight('#dfe9ff', 0.45); sf.position.set(600, 300, 300); solo.add(sf);
let soloObj = null, useSolo = false;
function showSolo(name, color) {
  if (soloObj) solo.remove(soloObj);
  soloObj = grp(solo);
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(window.PSTLS[name], 3)); g.computeVertexNormals();
  g.computeBoundingBox(); const b = g.boundingBox, c = b.getCenter(V()), sz = b.getSize(V());
  const m = mesh(g, color === 'blue' ? MAT.print2 : color === 'red' ? MAT.box : MAT.print, soloObj); m.position.set(-c.x, -c.y, -b.min.z);
  const span = Math.max(sz.x, sz.y, 40) * 1.6 + 40;
  const bed = mesh(new THREE.PlaneGeometry(span, span), M('#2b2f33', {roughness: 0.8}), soloObj); bed.position.z = -0.05; bed.castShadow = false;
  const grid = new THREE.GridHelper(span, Math.round(span / 10), '#555c63', '#3d4349'); grid.rotation.x = Math.PI / 2; grid.position.z = 0.02; soloObj.add(grid);
  const R = Math.max(sz.x, sz.y, sz.z * 1.2) * 0.5 + 6, d = R / Math.sin(Math.PI / 180 * 13);
  const dir = V(0.62, -0.95, 0.78).normalize();
  camera.position.copy(dir.multiplyScalar(d)).add(V(0, 0, sz.z * 0.4)); camera.lookAt(0, 0, sz.z * 0.4); camera.fov = 26; camera.updateProjectionMatrix();
  sk.target.position.set(0, 0, 0); useSolo = true;
  return [sz.x, sz.y, sz.z].map(v => +v.toFixed(1));
}

// ---------- labels overlay ----------
const frames = () => ({world, crane, trolley, spreader});
function project(frame, p) {
  const f = frames()[frame] || world; f.updateMatrixWorld(true);
  const v = f.localToWorld(V(...p)).project(camera); return [(v.x + 1) / 2 * W, (1 - v.y) / 2 * H];
}
const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');
function drawLabels(list, title, sub, note) {
  let s = '';
  for (const L of list || []) {
    const [x, y] = project(L.f || 'crane', L.p), left = (L.dx || 0) < 0;
    const lines = L.text.split('\n'), w = Math.max(...lines.map((l, i) => l.length * (i ? 8.4 : 10.2))) + 20, hgt = lines.length * 22 + 10;
    const top = (title ? (sub ? 92 : 62) : 0) + 8, bot = H - (note ? 44 : 0) - 8;
    const bx = Math.min(W - 8 - w, Math.max(8, left ? x + L.dx - w : x + (L.dx || 0)));
    const ty = Math.min(bot - hgt / 2, Math.max(top + hgt / 2, y + (L.dy || 0))), tx = left ? bx + w : bx;
    s += `<line x1="${x}" y1="${y}" x2="${tx}" y2="${ty}" class="ld"/><circle cx="${x}" cy="${y}" r="4.5" class="dot"/>`;
    s += `<rect x="${bx}" y="${ty - hgt / 2}" width="${w}" height="${hgt}" rx="6" class="lb"/>`;
    lines.forEach((l, i) => s += `<text x="${bx + 10}" y="${ty - hgt / 2 + 23 + i * 22}" class="${i ? 'l2' : 'l1'}">${esc(l)}</text>`);
  }
  if (title) s += `<rect x="0" y="0" width="${W}" height="${sub ? 92 : 62}" class="hd"/><text x="28" y="42" class="t">${esc(title)}</text>` + (sub ? `<text x="28" y="76" class="s">${esc(sub)}</text>` : '');
  if (note) s += `<rect x="0" y="${H - 44}" width="${W}" height="44" class="ft"/><text x="28" y="${H - 15}" class="n">${esc(note)}</text>`;
  document.getElementById('ov').innerHTML = s;
}

window.API = {
  build() { buildQuay(); buildCrane(); update(); return Object.keys(stl).length; },
  set(o) { Object.assign(S, o); update(); },
  cam(p, t, fov = 30, frame = 'world') { useSolo = false; const f = frames()[frame] || world; f.updateMatrixWorld(true); camera.position.copy(f.localToWorld(V(...p))); camera.lookAt(f.localToWorld(V(...t))); camera.fov = fov; camera.updateProjectionMatrix(); },
  look(names, mode) {      // mode 'ghost' or 'hide'; no names restores everything
    scene.traverse(o => { if (o.isMesh) { if (o.userData.base === undefined) o.userData.base = o.material; o.material = o.userData.base; o.visible = true; } });
    for (const n of names || []) for (const g of NAMED[n] || []) g.traverse(o => { if (o.isMesh) { if (mode === 'hide') o.visible = false; else o.material = MAT.ghost; } });
    rot.box.visible = !!S.carry; rot.magnet.material = S.mag ? MAT.magOn : MAT.magnet;
  },
  labels(list, title, sub, note) { drawLabels(list, title, sub, note); },
  render() { renderer.render(useSolo ? solo : scene, camera); },
  solo(n, c) { return showSolo(n, c); },
  unsolo() { useSolo = false; },
  shadow(c, r) { Object.assign(key.shadow.camera, {left: -r, right: r, top: r, bottom: -r}); key.target.position.set(...c); key.position.set(c[0] - 700, c[1] - 1100, c[2] + 1700); key.shadow.camera.updateProjectionMatrix(); },
  names: () => Object.keys(NAMED), S
};
}
