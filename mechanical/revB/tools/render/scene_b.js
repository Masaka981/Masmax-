// PORT-CRANE Rev B mechanical assembly scene (three.js r149, Z up, millimetres).
// Printed parts come from mechanical/build/asm/*.stl (drawn in assembly
// frames by cad/parts.scad); bought parts are modelled here from catalogue
// dimensions. Driven by render_stills.js / render_video.js (Playwright).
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
function rope(pts3, parent, r = 0.6) {
  const g = grp(parent);
  for (let i = 0; i < pts3.length - 1; i++) {
    const a = pts3[i], b = pts3[i + 1], len = a.distanceTo(b); if (len < 1e-3) continue;
    const m = mesh(new THREE.CylinderGeometry(r, r, len + 0.3, 6), MAT.rope, g); m.position.copy(a).add(b).multiplyScalar(0.5);
    m.quaternion.setFromUnitVectors(Y, b.clone().sub(a).normalize());
  }
  return g;
}

// thread wrapped round a capstan (TT frame of the group): n turns centred at height zc
function coil(parent, zc, n, r = P.CAP_PR) {
  const pts = [], k = Math.ceil(n * 24);
  for (let i = 0; i <= k; i++) { const a = 2 * Math.PI * n * i / k; pts.push(V(r * Math.cos(a), r * Math.sin(a), zc + (i / k - 0.5) * n * P.CAP_PITCH)); }
  return rope(pts, parent, 0.35);
}
const X = V(1, 0, 0), Y = V(0, 1, 0), Z = V(0, 0, 1);
Object.assign(MAT, {
  tt: M('#f3c013', {roughness: 0.5}), white: M('#f4f4f0', {roughness: 0.5}), can: M('#b9bec3', {metalness: 0.8, roughness: 0.3}),
  pcb: M('#1d4f91', {roughness: 0.5}), black: M('#18191b', {roughness: 0.4}), servo: M('#2b62c9', {roughness: 0.45}), red: M('#c8231b', {roughness: 0.5}),
  tube: M('#cdd3d8', {metalness: 0.75, roughness: 0.32, side: THREE.DoubleSide}), wire: M('#c22', {roughness: 0.6})
});

// ---------- rectangular aluminium tube: TUBE_W across, TUBE_H along `up` ----------
let tubeShape = null;
function tube(start, ax, len, parent, up = Z, name = 'frame') {
  if (!tubeShape) {
    const a = P.TUBE_W / 2, c = P.TUBE_H / 2, w = P.TUBE_WALL, s = new THREE.Shape();
    s.moveTo(-a, -c); s.lineTo(a, -c); s.lineTo(a, c); s.lineTo(-a, c); s.lineTo(-a, -c);
    const h = new THREE.Path(); h.moveTo(-a + w, -c + w); h.lineTo(-a + w, c - w); h.lineTo(a - w, c - w); h.lineTo(a - w, -c + w); h.lineTo(-a + w, -c + w); s.holes.push(h); tubeShape = s;
  }
  const g = new THREE.ExtrudeGeometry(tubeShape, {depth: len, bevelEnabled: false});
  const m = mesh(g, MAT.tube, parent); const z = ax.clone().normalize();
  let x = up.clone().cross(z); if (x.length() < 1e-6) x = X.clone().cross(z); x.normalize();
  m.matrixAutoUpdate = false; m.matrix.makeBasis(x, z.clone().cross(x), z).setPosition(start);
  return reg(name, m);
}

// ---------- bought parts ----------
function bearing608(parent) { const g = grp(parent); cyl(11, 7, MAT.steel, g); cyl(7.2, 7.2, M('#2d3237'), g); cyl(4, 7.4, MAT.dark, g, 12); return g; }
// TT gear motor in the TT frame (shaft on z, drive face z = 0, can toward +x)
function ttMotor(parent, name, sensor = true) {
  const g = grp(parent), gb = P.TT_GB, sx = P.TT_SX;
  mesh(new THREE.BoxGeometry(gb[0], gb[1], gb[2]), MAT.tt, g).position.set(gb[0] / 2 - sx, 0, gb[2] / 2);
  const can = cyl(P.TT_CAN[1] / 2, P.TT_CAN[0], MAT.can, g, 28); can.rotation.set(0, Math.PI / 2, 0); can.scale.set(P.TT_CAN[2] / P.TT_CAN[1], 1, 1); can.position.set(gb[0] - sx + P.TT_CAN[0] / 2, 0, gb[2] / 2);
  const cap = cyl(4, 2, MAT.black, g, 16); cap.rotation.set(0, Math.PI / 2, 0); cap.position.set(gb[0] - sx + P.TT_CAN[0] + 1, 0, gb[2] / 2);
  for (const [dy, m] of [[3, MAT.red], [-3, MAT.black]]) { const w = cyl(0.7, 30, m, g, 6); w.rotation.set(0, Math.PI / 2, 0); w.position.set(gb[0] - sx + P.TT_CAN[0] + 15, dy, gb[2] / 2); }
  for (const z of [-0.6, gb[2] + 0.6]) cyl(3.6, 1.2, MAT.tt, g, 20).position.z = z;
  const sh = grp(g); const s1 = cyl(P.TT_SH[0] / 2, gb[2] + 2 * P.TT_SH[2], MAT.white, sh, 16); s1.position.z = gb[2] / 2;
  mesh(new THREE.BoxGeometry(2.2, 6, gb[2] + 2 * P.TT_SH[2] + 0.2), MAT.dark, sh).position.set(0, 0, gb[2] / 2);
  for (const h of P.TT_HOLES) { rod(1.4, gb[2] + 7, MAT.dark, g, [h[0], h[1], gb[2] / 2 + 1], Z, 8); cyl(2.9, 2.4, MAT.dark, g, 6).position.set(h[0], h[1], -1.2); }
  if (sensor) {                       // LM393 slot sensor board, vertical, opto at the bottom end
    const z0 = gb[2] + P.CR_T + 0.5, y0 = P.SENS_Y;
    mesh(new THREE.BoxGeometry(P.SENS_PCB[0], P.SENS_PCB[2], P.SENS_PCB[1]), MAT.pcb, g).position.set(0, y0 - 0.8, z0 + 16);
    for (const [a, b] of [[z0, z0 + 3.3], [z0 + 8.3, z0 + 11.7]]) mesh(new THREE.BoxGeometry(5, 11, b - a), MAT.black, g).position.set(0, y0 + 5.5, (a + b) / 2);
    for (let i = 0; i < 3; i++) mesh(new THREE.BoxGeometry(0.64, 0.64, 6), MAT.steel, g).position.set(-2.54 + i * 2.54, y0 - 3, z0 + 33);
    mesh(new THREE.BoxGeometry(1.6, 1, 1.2), MAT.red, g).position.set(4, y0 + 0.5, z0 + 20);
    rod(1.4, 10, MAT.dark, g, [0, y0 - 3, z0 + 26], Y, 8);
  }
  if (name) reg(name, g);
  g.userData.shaft = sh;
  return g;
}
function mg996r(parent) {             // spreader frame, hanging upside down, body centred, shaft at (0, SP_HY) pointing down
  const g = reg('servo', grp(parent)), b = P.MG, t = P.MG_TAB, tz = P.SV_Z + b[2] - t[2] - t[1];
  mesh(new THREE.BoxGeometry(b[1], b[0], b[2]), MAT.black, g).position.set(0, 0, P.SV_Z + b[2] / 2);
  mesh(new THREE.BoxGeometry(b[1], t[0], t[1]), MAT.black, g).position.set(0, 0, tz + t[1] / 2);
  cyl(6.5, 2.5, MAT.black, g, 24).position.set(0, P.SP_HY, P.SV_Z - 1.25);
  cyl(2.9, 3, MAT.brass, g, 16).position.set(0, P.SP_HY, P.SV_Z - 3);
  for (const x of [-P.MG_HOLES[1] / 2, P.MG_HOLES[1] / 2]) for (const y of [-P.MG_HOLES[0] / 2, P.MG_HOLES[0] / 2]) rod(1.5, 10, MAT.dark, g, [x, y, tz + 1], Z, 8);
  const lab = mesh(new THREE.BoxGeometry(0.3, 30, 14), MAT.white, g); lab.position.set(b[1] / 2 + 0.1, 0, P.SV_Z + 20);
  const wire = mesh(new THREE.BoxGeometry(3, 1, 30), M('#a05a2c'), g); wire.position.set(0, b[0] / 2 + 0.6, P.SV_Z + 24);
  return g;
}
function horn(parent) {               // stock double horn, arm HORN_R each side, under the servo face
  const g = grp(parent); cyl(4, 3, MAT.white, g, 16).position.z = P.SV_Z - 4.5 - 1.5;
  mesh(new THREE.BoxGeometry(2 * P.HORN_R + 6, 6, 2), MAT.white, g).position.z = P.SV_Z - 4.5 - 1;
  for (const x of [-P.HORN_R, P.HORN_R]) rod(1, P.SV_Z - 4.5 - P.LOCK_Z + 3.4, MAT.steel, g, [x, 0, (P.SV_Z - 4.5 + P.LOCK_Z - 3.4) / 2], Z, 8);
  return g;
}
function kw12(parent, drop = 6) {     // body centred: L on x, T on y, H on z; roller lever on the -z face
  const g = grp(parent); mesh(new THREE.BoxGeometry(20, 6.4, 10), MAT.sw, g);
  for (const x of [-7, 0, 7]) mesh(new THREE.BoxGeometry(0.6, 3, 4), MAT.brass, g).position.set(x, 0, 6.5);
  const lev = mesh(new THREE.BoxGeometry(17, 3.6, 0.4), MAT.steel, g); lev.position.set(1.5, 0, -5 - drop / 2); lev.rotation.y = Math.atan2(drop, 17);
  const r = cyl(2.4, 3.2, M('#dddddd'), g, 16); r.rotation.set(Math.PI / 2, 0, 0); r.position.set(9.5, 0, -5 - drop - 1.2);
  return g;
}
function bolt(parent, pos, axis, len, head = 6.5) {   // M8 by default
  const g = rod(4, len, MAT.dark, parent, pos, axis, 12); const h = cyl(head, 5.3, MAT.dark, g, 6); h.position.z = len / 2 + 2.6; return reg('bolts', g);
}

// =================================================================
//  Crane
// =================================================================
const S = {g: 250, t: 300, h: 300, lk: 0, carry: false, hTop: 475};
const TX = 34, GY0 = -22;             // world X = t + 34, crane centre Y = g - 22
const world = grp(scene); let crane, trolley, spreader, dyn; const rot = {};

function buildQuay() {
  reg('base', mesh(new THREE.BoxGeometry(1030, 1020, 18), MAT.wood, world)).position.set(285, 250, 9);
  reg('base', mesh(new THREE.BoxGeometry(760, 1000, 22), MAT.deck, world)).position.set(150, 250, 29);
  reg('base', mesh(new THREE.BoxGeometry(270, 1020, 4), M('#3f7fa8', {roughness: 0.3, metalness: 0.1}), world)).position.set(665, 250, 20);
  reg('ship', mesh(new THREE.BoxGeometry(180, 480, 18), M('#7d2a22', {roughness: 0.7}), world)).position.set(650, 230, 31);
  for (const rx of P.RAIL_X) {
    tube(V(rx, P.RAIL_Y[0], P.DECK_Z + P.TUBE_H / 2), Y, P.RAIL_Y[1] - P.RAIL_Y[0], world, Z, 'rails');
    const r0 = grp(world, rx, P.RAIL_Y[0], P.RAIL_TOP); part('rail_end', r0);
    const r1 = grp(world, rx, P.RAIL_Y[1], P.RAIL_TOP); r1.rotation.z = Math.PI; part('rail_end', r1);
  }
  // electronics
  const tr = grp(world, -215, 470, 18); part('electronics_tray', tr, MAT.print2);
  mesh(new THREE.BoxGeometry(101.6, 53.3, 1.6), M('#1f6f9b'), tr).position.set(50.8, 26.6, 9.8);
  for (let i = 0; i < 3; i++) mesh(new THREE.BoxGeometry(8, 40, 8), MAT.black, tr).position.set(60 + i * 12, 30, 14);
  mesh(new THREE.BoxGeometry(84, 57, 9), M('#f2f2ee'), tr).position.set(42, 90.5, 6.5);
  for (const x of [20, 50]) { mesh(new THREE.BoxGeometry(20.3, 20.3, 1.6), M('#6b2fa0'), tr).position.set(x, 90, 14); mesh(new THREE.BoxGeometry(6, 6, 1.5), MAT.black, tr).position.set(x, 90, 15.5); }
  mesh(new THREE.BoxGeometry(22, 43, 12), M('#1e3c8c'), tr).position.set(73, 90, 15);
  const stop = grp(world, -150, 650, 18); mesh(new THREE.BoxGeometry(70, 70, 30), M('#f2cf3b'), stop).position.z = 15; cyl(15, 12, M('#dd2016'), stop).position.z = 36;
  // yard (same slots as the console: world X = t + 34)
  const C = [MAT.box, MAT.box2, MAT.box3], bays = [78, 228, 378], slots = [30, 70, 250, 300, 350, 550, 590, 630, 670].map(t => t + TX);
  const yard = [[0,0,0,0,0,2,3,1,2],[0,0,1,0,0,3,2,4,1],[0,0,0,0,0,1,2,2,3]]; let k = 0;
  yard.forEach((row, b) => row.forEach((n, i) => { for (let l = 0; l < n; l++) { const m = reg('yard', part('container40', grp(world, slots[i], bays[b], P.DECK_Z + l * 30), b === 1 && i === 2 ? (k++, MAT.box) : C[k++ % 3])); reg(`yard_${b}_${i}_${l}`, m); } }));
}

function placeTT(parent, pos, a, b, c, name) {   // TT frame axes x, y, z -> a, b, c
  const g = grp(parent, ...pos); basis(g, a, b, c); const m = ttMotor(g, name);
  part('enc_disc', g, MAT.print2); const disc = g.children[g.children.length - 1];
  part('capstan', g, MAT.print2); const cap = g.children[g.children.length - 1];
  return {g, m, disc, cap};
}

function buildCrane() {
  crane = grp(world, 0, S.g + GY0, 0);
  rot.spin = [];                                    // [object, local axis, ratio, source]
  const spin = (o, ax, k, src) => (rot.spin.push([o, ax, k, src]), o);
  for (const rx of P.RAIL_X) {
    const land = rx === P.RAIL_X[0];
    const rail = grp(crane, rx, 0, P.RAIL_TOP);
    for (const y of [-P.LEG_Y, P.LEG_Y]) {
      const b = grp(rail, 0, y, 0); part('bogie', b);
      for (const wy of [-P.BG_WY, P.BG_WY]) {
        const w = grp(b, 0, wy, P.B_R); aim(w, X); spin(bearing608(w), 'z', -1 / P.B_R, 'g'); reg('rollers', w);
        bolt(b, [0, wy, P.B_R], X, 22);
        if (land) for (const sx of [-1, 1]) { const gw = grp(b, sx * (P.W2 + P.B_R), wy, -P.H2); spin(bearing608(gw), 'z', sx / P.B_R, 'g'); reg('rollers', gw); bolt(b, [sx * (P.W2 + P.B_R), wy, 8], V(0, 0, -1), 36); }
      }
      if (land && y < 0) { const sg = grp(b, P.GSW[0] + 3.2, P.GSW[1] - 5, P.GSW[2] + 10); basis(sg, Z, X, Y); reg('gantry_switch', kw12(sg, 3)); }
    }
    tube(V(0, -P.LEG_Y - 20, P.SILL_Z), Y, 2 * P.LEG_Y + 40, rail, Z, 'sill');
    part('gantry_drive', rail);
    const td = placeTT(rail, [P.G_CAP_X, 0, P.G_TT_Z], V(-1, 0, 0), V(0, -1, 0), Z, 'gantry_motor');
    for (const o of [td.m.userData.shaft, td.disc, td.cap]) spin(o, 'z', 1 / P.CAP_PR, 'g');
    reg('gthread', coil(td.g, P.G_TH_Z - P.G_TT_Z, 4));
    for (const y of [-P.LEG_Y, P.LEG_Y]) {
      tube(V(rx, y, P.LEG_Z0), Z, P.LEG_Z1 - P.LEG_Z0, crane, X, 'legs');
      const pt = grp(crane, rx, y, P.BEAM_Z); land ? basis(pt, Z, Y, V(-1, 0, 0)) : basis(pt, Z, V(0, -1, 0), X); reg('tee', part('tee_portal', pt));
      const tt = grp(crane, rx, y, P.TOP_Z); basis(tt, Y, V(-1, 0, 0), Z); reg('tee', part('tee_top', tt));
      const gs = grp(crane, rx, 0, 0); if (y < 0) gs.rotation.z = Math.PI; part('girder_saddle', gs);
    }
    tube(V(rx, -P.LEG_Y - P.JBH, P.TOP_Z), Y, 2 * (P.LEG_Y + P.JBH), crane, Z, 'ties');
  }
  for (const y of [-P.LEG_Y, P.LEG_Y]) tube(V(P.RAIL_X[0] + P.JBH, y, P.BEAM_Z), X, P.RAIL_X[1] - P.RAIL_X[0] - 2 * P.JBH, crane, Z, 'portal');
  for (const y of [-P.GY, P.GY]) tube(V(P.G_X0, y, P.GIRDER_Z), X, P.G_X1 - P.G_X0, crane, Z, 'girders');
  for (const tx of P.TIE_X) {
    tube(V(tx, -P.GY - P.JBH, P.TIE_Z), Y, 2 * (P.GY + P.JBH), crane, Z, 'ties');
    for (const y of [-P.GY, P.GY]) part('cross_clamp', grp(crane, tx, y, P.GIRDER_Z));
  }
  // --- hoist (machinery at the back end) ---
  part('hoist_block', crane); const hb = grp(crane, 0, 0, P.GIRDER_Z); hb.rotation.x = Math.PI; part('hoist_block', grp(hb, 0, 0, -P.GIRDER_Z));
  rot.drum = grp(crane, P.HOIST_X, 0, P.DRUM_Z); part('hoist_drum', grp(rot.drum, -P.HOIST_X, 0, -P.DRUM_Z), MAT.print2);
  rod(4, 276, MAT.steel, rot.drum, [0, -17, 0], Y, 16);
  for (const s of [-1, 1]) { const bg = grp(crane, P.HOIST_X, s * (P.HB_F - 3.5), P.DRUM_Z); aim(bg, Y); bearing608(bg); }
  part('hoist_motor_mount', crane); part('shaft_coupler', grp(rot.drum, -P.HOIST_X, 0, -P.DRUM_Z), MAT.print2);
  const hm = placeTT(crane, [P.HOIST_X, P.HM_TT_Y, P.DRUM_Z], Z, X, Y, 'hoist_motor'); hm.cap.visible = false;
  rot.hoistTT = [hm.m.userData.shaft, hm.disc];
  part('hoist_limit', crane); rot.slider = grp(crane); part('limit_slider', rot.slider);
  const ls = grp(crane, P.HOIST_X, -161, P.GIRDER_Z + 15); basis(ls, Z, V(-1, 0, 0), V(0, -1, 0)); reg('limit_switch', kw12(ls, 3));
  // --- trolley drive and boom tip ---
  part('trolley_drive', crane);
  const tdr = placeTT(crane, [P.T_CAP_X, P.THREAD_Y, P.T_TT_Z], V(-1, 0, 0), V(0, -1, 0), Z, 'trolley_motor');
  for (const o of [tdr.m.userData.shaft, tdr.disc, tdr.cap]) spin(o, 'z', 1 / P.CAP_PR, 't');
  reg('tthread', coil(tdr.g, P.THREAD_Z - P.T_TT_Z, 4));
  part('tip_bracket', crane);
  const ti = grp(crane, P.TIP_IDLER_X, P.THREAD_Y, P.THREAD_Z); ti.rotation.x = Math.PI / 2; part('sheave', ti, MAT.print2); const tb = grp(ti); aim(tb, Y); bearing608(tb);
  spin(ti, 'y', 1 / P.SHEAVE_PR, 't'); reg('tip_sheave', ti);
  bolt(crane, [P.TIP_IDLER_X, P.THREAD_Y, P.THREAD_Z + 6], V(0, 0, -1), 34);
  // --- trolley ---
  trolley = grp(crane, S.t + TX, 0, 0);
  for (const s of [1, -1]) {
    const tk = grp(trolley); tk.rotation.z = s > 0 ? 0 : Math.PI; part('trolley_truck', tk);
    for (const x of [-P.TW_X, P.TW_X]) {
      const w = grp(tk, x, P.GY, P.TW_Z); part('trolley_wheel', w, MAT.print2); const b = grp(w); aim(b, Y); bearing608(b);
      spin(w, 'y', s / P.TW_R, 't'); reg('wheels', w);
      bolt(tk, [x, P.GY - 5, P.TW_Z], Y, 24);
    }
    if (s > 0) { const tsw = grp(tk, P.TSW[0] + 5, P.TSW[1] + 3.2, P.TSW_Z + 15); basis(tsw, Z, V(0, -1, 0), X); reg('trolley_switch', kw12(tsw, 3)); }
  }
  for (const x of [-P.CT_X, P.CT_X]) tube(V(x, -P.CT_LEN / 2, P.CT_Z), Y, P.CT_LEN, trolley, Z, 'cross_tubes');
  rot.tsheaves = [];
  for (const x of [-P.CT_X, P.CT_X]) {
    part('sheave_hanger', grp(trolley, x - P.CT_X, 0, 0));
    const h2 = grp(trolley, x, 0, 0); h2.rotation.z = Math.PI; part('sheave_hanger', grp(h2, -P.CT_X, 0, 0));
    for (const y of [-P.ROPE_Y, P.ROPE_Y]) {
      const sv = grp(trolley, x, y, P.SHEAVE_Z); part('sheave', sv, MAT.print2); const b = grp(sv); aim(b, Y); bearing608(b); rot.tsheaves.push([sv, x]);
      bolt(trolley, [x, y + Math.sign(y) * 3, P.SHEAVE_Z], V(0, -Math.sign(y), 0), 36);
    }
  }
  // --- spreader ---
  spreader = grp(crane, S.t + TX, 0, S.h);
  part('spreader', spreader);
  for (const sx of [1, -1]) for (const sy of [1, -1]) { const c = grp(spreader); c.scale.set(sx, sy, 1); part('spreader_guide', c); }
  rot.ssheaves = [];
  for (const y of [-P.ROPE_Y, P.ROPE_Y]) { const sv = grp(spreader, 0, y, P.SP_AXLE_Z); part('sheave', sv, MAT.print2); const b = grp(sv); aim(b, Y); bearing608(b); rot.ssheaves.push(sv); bolt(spreader, [0, y + Math.sign(y) * 3, P.SP_AXLE_Z], V(0, -Math.sign(y), 0), 30); }
  mg996r(spreader); rot.horn = horn(grp(spreader, 0, P.SP_HY, 0)); reg('linkage', rot.horn);
  rot.locks = [];
  for (const s of [1, -1]) {
    const side = grp(spreader); side.rotation.z = s > 0 ? 0 : Math.PI;
    const piv = grp(side, 0, P.TL_Y, 0), inner = grp(piv, 0, -P.TL_Y, 0);
    part('twistlock', inner, MAT.dark); part('lock_crank', inner, MAT.print2); reg('linkage', piv);
    const link = grp(side); part(s > 0 ? 'lock_link' : 'lock_link_b', link, MAT.print2); reg('linkage', link);
    rot.locks.push([piv, link]);
  }
  const lsw = grp(spreader, P.LSW[0] + 3.2, P.LSW[1] + 10, 9); basis(lsw, Y, V(-1, 0, 0), Z); reg('landed_switch', kw12(lsw, 5));
  rot.box = grp(spreader, 0, 0, -30); part('container40', rot.box, MAT.box);
  dyn = grp(world);
}

function update() {
  while (dyn.children.length) { const c = dyn.children.pop(); c.traverse(o => o.geometry && o.geometry.dispose()); }
  const g = S.g, t = S.t + TX, h = S.h, yc = g + GY0;
  crane.position.y = yc; trolley.position.x = t; spreader.position.set(t, 0, h);
  rot.box.visible = !!S.carry;
  const src = {g, t: S.t};
  for (const [o, ax, k, s] of rot.spin) o.rotation[ax] = src[s] * k;
  // gantry: thread fixed at both rail ends, tangent to the capstan (4 wraps, drawn in buildCrane)
  for (const rx of P.RAIL_X) {
    const x = rx + P.G_TH_X, z = P.RAIL_TOP + P.G_TH_Z;
    reg('gthread', rope([V(x, P.RAIL_Y[0] + 2, z), V(x, P.RAIL_Y[1] - 2, z)], dyn, 0.35));
  }
  // trolley: horizontal loop capstan -> tip sheave, both ends anchored on the +Y truck
  const tp = pathPts([{p: [t - 38, P.T_ANCH_Y]}, {c: [P.T_CAP_X, P.THREAD_Y], r: P.CAP_PR, s: 1}, {c: [P.TIP_IDLER_X, P.THREAD_Y], r: P.SHEAVE_PR, s: 1}, {p: [t + 38, P.T_ANCH_Y]}]);
  reg('tthread', rope(tp.map(p => V(p[0], yc + p[1], P.THREAD_Z)), dyn, 0.35));
  // ropes: drum -> trolley sheave A -> spreader sheave -> trolley sheave B -> dead end on the tip bracket
  const sz = h + P.SP_AXLE_Z, paid = 2 * (S.hTop - h);
  for (const y of [-P.ROPE_Y, P.ROPE_Y]) {
    const rp = pathPts([{p: [P.HOIST_X, P.ROPE_Z]}, {c: [t - P.SHEAVE_X, P.SHEAVE_Z], r: P.SHEAVE_PR, s: -1}, {c: [t, sz], r: P.SHEAVE_PR, s: 1},
      {c: [t + P.SHEAVE_X, P.SHEAVE_Z], r: P.SHEAVE_PR, s: -1}, {p: [P.TIE_X[1] + 6, P.ROPE_Z]}]);
    reg('ropes', rope(rp.map(p => V(p[0], yc + y, p[1])), dyn));
    const turns = (S.hTop + 40 - h) * 2 / (2 * Math.PI * P.DRUM_PR);
    const wg = grp(dyn, P.HOIST_X, yc + y, P.DRUM_Z); aim(wg, Y); cyl(P.DRUM_PR + 0.25, Math.min(22, 1 + turns * 0.7), MAT.rope, wg, 32);
  }
  const drumA = paid / P.DRUM_PR;
  rot.drum.rotation.y = -drumA; for (const o of rot.hoistTT) o.rotation.z = -drumA;
  rot.slider.position.y = -147 + drumA / (2 * Math.PI) * 1.25 - P.LIMIT_SLIDER_Y;
  rot.tsheaves.forEach(([s, x]) => s.rotation.y = x < 0 ? (paid + S.t) / P.SHEAVE_PR : S.t / P.SHEAVE_PR);
  rot.ssheaves.forEach(s => s.rotation.y = -((S.hTop - h) + S.t) / P.SHEAVE_PR);
  // twistlocks: crank from -45 (open) to +45 deg (locked); parallelogram links follow the horn
  const th = (-45 + 90 * S.lk) * Math.PI / 180, r = P.HORN_R, a0 = -Math.PI / 4;
  rot.horn.rotation.z = th;
  for (const [piv, link] of rot.locks) { piv.rotation.z = th - a0; link.position.set(r * Math.cos(th) - r * Math.cos(a0), r * Math.sin(th) - r * Math.sin(a0), 0); }
}

// ---------- single printed part, print orientation (part sheets) ----------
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
  const m = mesh(g, color === 'blue' ? MAT.print2 : color === 'red' ? MAT.box : color === 'dark' ? MAT.dark : MAT.print, soloObj); m.position.set(-c.x, -c.y, -b.min.z);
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
  look(names, mode) {
    scene.traverse(o => { if (o.isMesh) { if (o.userData.base === undefined) o.userData.base = o.material; o.material = o.userData.base; o.visible = true; } });
    for (const n of names || []) for (const g of NAMED[n] || []) g.traverse(o => { if (o.isMesh) { if (mode === 'hide') o.visible = false; else o.material = MAT.ghost; } });
    rot.box.visible = !!S.carry;
  },
  labels(list, title, sub, note) { drawLabels(list, title, sub, note); },
  render() { renderer.render(useSolo ? solo : scene, camera); },
  solo(n, c) { return showSolo(n, c); },
  unsolo() { useSolo = false; },
  shadow(c, r) { Object.assign(key.shadow.camera, {left: -r, right: r, top: r, bottom: -r}); key.target.position.set(...c); key.position.set(c[0] - 700, c[1] - 1100, c[2] + 1700); key.shadow.camera.updateProjectionMatrix(); },
  names: () => Object.keys(NAMED), count: n => (NAMED[n] || []).length,
  where(n) { crane.updateMatrixWorld(true); const inv = crane.matrixWorld.clone().invert(); return (NAMED[n] || []).map(o => { const b = new THREE.Box3().setFromObject(o); return [b.min.applyMatrix4(inv), b.max.applyMatrix4(inv)].map(v => [v.x, v.y, v.z].map(q => +q.toFixed(1))); }); },
  S
};
}
