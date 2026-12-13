// Rev B labelled close-ups (crane frame: X across the quay = world X, Y along the rails relative to the
// crane centre, Z up from the desk; mm). Trolley frame: X relative to the trolley centre. Spreader frame:
// origin at the centre of the spreader underside.
const T = 300, TX = T + 34;         // firmware t and trolley world X used for most close-ups
const HIDE_TOP = ['girders', 'ties', 'portal', 'legs', 'tee', 'girder_saddle', 'cross_clamp'];
module.exports = [
  {id: 'overview', title: 'PORT-CRANE Rev B: mechanical assembly', sub: 'Frame: 3/4 in (19.05 mm) aluminium square tube  ·  4 TT gear motors with encoders  ·  608 bearings  ·  MG996R twistlock spreader  ·  thread capstan drives  ·  3 mm printed walls',
    set: {g: 250, t: T, h: 300, carry: true, lk: 1}, p: [1650, -1150, 1300], t: [330, 0, 300], fov: 31, labels: [
      {p: [95, 0, 80], text: 'Gantry drive (x2)\nTT motor + thread capstan', dx: -190, dy: 170},
      {p: [200, -112, 100], text: 'Bogies (x4)\n608 rollers on a tube rail', dx: -230, dy: 0},
      {p: [TX, 0, 630], text: 'Trolley\nflanged wheels on 608s', dx: 200, dy: -80},
      {p: [-45, 0, 575], text: 'Hoist: TT + M8 rod drum\nscrew limit switch', dx: -60, dy: -150},
      {p: [TX, 0, 316], text: 'Spreader\nMG996R twistlock gripper', dx: 290, dy: 140},
      {p: [500, -112, 400], text: 'Legs, girders, ties:\n19.05 x 0.85 alu tube', dx: 170, dy: 60},
      {p: [815, 0, 575], text: 'Boom tip: 608 thread sheave\n+ rope dead-ends', dx: 40, dy: 150}]},

  {id: 'gantry', title: '1. Gantry travel: thread capstan on a TT motor', sub: 'A 0.6 mm braided thread is fixed at both rail ends and wraps 4 turns round the capstan: the motor winds itself along it. One drive per rail, each with its own encoder.',
    set: {g: 250, t: T, h: 300}, look: ['legs', 'portal'], mode: 'hide', p: [40, -215, 190], t: [165, 0, 75], fov: 32, labels: [
      {p: [110, 5, 80], text: 'TT gear motor 1:48', dx: -160, dy: -110},
      {p: [155.7, -12, 96], text: 'encoder disc + slot sensor', dx: -120, dy: -170},
      {p: [155.7, -6.3, 50], text: 'capstan Ø12.6, helical groove\n(4 wraps of thread)', dx: -240, dy: 120},
      {p: [162, -95, 56.5], text: 'thread fixed at both rail ends', dx: 150, dy: 120},
      {p: [190, -20, 112], text: 'gantry_drive (printed)\nclamps the sill tube', dx: 160, dy: -150},
      {p: [200, -112, 120], text: 'bogie', dx: 200, dy: -20}]},

  {id: 'omega_top', title: '1a. Capstan drive from above', sub: 'The thread enters and leaves the capstan in a straight line: it needs no idlers. 39.6 mm of travel per motor turn; the helical groove keeps the 4 wraps from riding over each other.',
    set: {g: 250, t: T, h: 300}, look: ['gantry_drive', 'legs', 'sill', 'tee', 'portal', 'girders', 'ties', 'bogie', 'cross_clamp', 'girder_saddle', 'gantry_motor', 'enc_disc'], mode: 'ghost',
    p: [140, -60, 260], t: [160, 0, 56], fov: 30, labels: [
      {p: [155.7, 0, 66], text: 'capstan (on the TT shaft)', dx: -230, dy: -40},
      {p: [162, -60, 56.5], text: 'to the -Y rail-end cleat', dx: 140, dy: 40},
      {p: [162, 60, 56.5], text: 'to the +Y rail-end cleat', dx: 140, dy: -40}]},

  {id: 'bogie', title: '1b. Bogie: 608 load rollers + guide rollers', sub: 'Load rollers ride on top of the rail tube; on the land rail two vertical 608s grip its sides (the sea side floats, so no binding).',
    set: {g: 250, t: T, h: 300}, look: ['gantry_drive', 'gantry_motor', 'gthread', 'enc_disc', 'capstan'], mode: 'hide', p: [330, -300, 125], t: [200, -112, 75], fov: 30, labels: [
      {p: [204, -134, 72], text: '608 load roller on an M8 axle', dx: 150, dy: -120},
      {p: [220.5, -134, 49.5], text: '608 guide roller\n(vertical M8 bolt)', dx: 150, dy: 110},
      {p: [200, -112, 128], text: 'leg plugs in on top', dx: -200, dy: -110},
      {p: [175, -95, 95], text: 'sill tube passes through', dx: -220, dy: 0},
      {p: [219, -139, 100], text: 'gantry home switch (KW12)', dx: 160, dy: -40},
      {p: [240, -200, 49.5], text: 'rail: 19.05 tube on the deck', dx: 110, dy: 120}]},

  {id: 'frame', title: '1c. Tube frame and printed joints', sub: 'All tubes are 19.05 x 0.85 mm aluminium cut square. Joints clamp with M3 set screws (nut slots); load joints are pinned with M4 bolts.',
    set: {g: 250, t: 600, h: 300}, p: [-150, -430, 780], t: [170, -90, 590], fov: 33, labels: [
      {p: [200, -112, 640], text: 'tee: leg -> top tie', dx: 130, dy: -110},
      {p: [200, -101, 560], text: 'girder_saddle: open-top U,\nthe trolley wheels pass over it', dx: 150, dy: 60},
      {p: [-117, -90, 548], text: 'cross_clamp: end tie\nunder the girder end', dx: -40, dy: 150},
      {p: [60, -90, 569], text: 'girder', dx: 60, dy: 140},
      {p: [200, -30, 645], text: 'top tie', dx: -150, dy: -100},
      {p: [200, -112, 400], text: 'leg', dx: 130, dy: 40}]},

  {id: 'trolley', title: '2. Trolley: two trucks on flanged 608 wheels', sub: 'The wheels run on top of the girder tubes; the inner flanges set the gauge. Two cross tubes join the trucks and carry the 4 sheave hangers.',
    set: {g: 250, t: T, h: 360}, look: ['ties', 'tee'], mode: 'hide', p: [TX + 210, 270, 780], t: [TX, 0, 585], fov: 30, labels: [
      {f: 'trolley', p: [25, 94, 582.5], text: 'flanged wheel on a 608\n(cantilever M8 axle)', dx: 120, dy: 200},
      {f: 'trolley', p: [40, 76, 620], text: 'trolley_truck (x2)', dx: 260, dy: -60},
      {f: 'trolley', p: [-27, -40, 623], text: 'cross tube (x2)', dx: -140, dy: -170},
      {f: 'trolley', p: [-27, 21, 620], text: 'sheave hanger (x4)', dx: -60, dy: -230},
      {f: 'trolley', p: [-27, -36, 545], text: 'rope sheave on a 608', dx: -200, dy: 120},
      {f: 'trolley', p: [38, 66, 580], text: 'thread: both ends in cleats\non the +Y truck', dx: 150, dy: 150}]},

  {id: 'trolley_drive', title: '2a. Trolley drive at the boom root', sub: 'TT motor stands on the bracket, shaft down: its capstan winds a horizontal thread loop. Slide the bracket along the girders to tension the thread.',
    set: {g: 250, t: 200, h: 360}, p: [60, 250, 760], t: [-75, 50, 585], fov: 30, labels: [
      {p: [-125, 60, 612], text: 'trolley TT motor', dx: -170, dy: -110},
      {p: [-80, 56, 619], text: 'encoder disc + sensor', dx: 100, dy: -140},
      {p: [-80, 49.7, 580], text: 'capstan (under the bracket)', dx: -150, dy: -230},
      {p: [-90, 98, 560], text: 'trolley_drive bracket\nclamps the girders', dx: -60, dy: 160},
      {p: [20, 63.5, 580], text: 'thread -> trolley', dx: 160, dy: 120},
      {p: [-20, 49.3, 580], text: 'return run from the tip', dx: -120, dy: 170},
      {p: [-45, 94, 586], text: 'hoist block rib = trolley striker', dx: 170, dy: 160}]},

  {id: 'tip', title: '2b. Boom tip: thread sheave and rope dead-ends', sub: 'A standard sheave on a 608 lies flat in a 3 mm fork and turns the trolley thread back; the two hoist ropes are tied off on the posts.',
    set: {g: 250, t: 600, h: 300}, p: [950, 190, 700], t: [805, 10, 565], fov: 30, labels: [
      {p: [802, 56, 584], text: 'tip sheave (608), horizontal', dx: 150, dy: -100},
      {p: [818, 36, 568], text: 'rope dead-end (+Y)', dx: 160, dy: 60},
      {p: [818, -36, 568], text: 'rope dead-end (-Y)', dx: -200, dy: 120},
      {p: [811, -10, 560], text: 'tip_bracket (printed)', dx: -220, dy: -130},
      {p: [817, -60, 538], text: 'end tie + cross clamp', dx: -160, dy: 190}]},

  {id: 'hoist', title: '3. Hoist: TT motor -> M8 rod -> Ø20 drum', sub: 'The drum sits on an M8 threaded rod carried by two 608s in the hoist blocks. Stopped, the motor is in brake mode and the 1:48 gearbox holds the load.',
    set: {g: 250, t: 200, h: 300}, look: ['trolley_motor', 'trolley_drive'], mode: 'ghost', p: [150, 100, 740], t: [-45, 50, 560], fov: 40, labels: [
      {p: [-45, 145, 600], text: 'hoist TT motor', dx: 120, dy: -170},
      {p: [-45, 156, 560], text: 'encoder disc', dx: 150, dy: 60},
      {p: [-45, 121, 560], text: 'hoist_motor_mount\n(shaft_coupler inside: D -> M8)', dx: 60, dy: 170},
      {p: [-45, 94, 582], text: 'hoist_block: 608,\nclamps the girder', dx: -40, dy: -180},
      {p: [-45, 20, 575], text: 'drum Ø20, 2 rope\ncompartments', dx: -150, dy: -150},
      {p: [-45, -62, 560], text: 'M8 threaded rod', dx: -150, dy: 150}]},

  {id: 'limit', title: '3a. Screw limit switch (hoist top)', sub: 'A nut in the slider rides on the M8 rod: 1.25 mm per drum turn. At hTop it presses the KW12: homing reference and over-travel stop.',
    set: {g: 250, t: 200, h: 475}, look: ['girders'], mode: 'ghost', p: [70, -270, 690], t: [-45, -135, 565], fov: 30, labels: [
      {p: [-45, -139, 588], text: 'limit_slider (M8 nut inside)', dx: 150, dy: -110},
      {p: [-45, -160, 580], text: 'KW12 hoist-top switch', dx: -220, dy: -110},
      {p: [-55, -125, 545], text: 'hoist_limit body\n(slot stops the slider turning)', dx: -240, dy: 110},
      {p: [-38, -94, 578], text: '-Y hoist block (608)', dx: 160, dy: 110},
      {p: [-45, -60, 560], text: 'drum', dx: 160, dy: 20}]},

  {id: 'reeving', title: '3b. Rope reeving: 2 ropes x 2 falls', sub: 'drum -> trolley sheave A -> spreader sheave -> trolley sheave B -> tied at the boom tip. Trolley travel does not lift or lower the load.',
    set: {g: 250, t: T, h: 300}, look: ['girders', 'ties', 'trolley_truck', 'trolley_wheel', 'wheels'], mode: 'ghost', p: [TX, -760, 470], t: [TX - 20, 0, 440], fov: 32, labels: [
      {f: 'trolley', p: [-27, -36, 556.5], text: 'sheave A (from the drum)', dx: -240, dy: -70},
      {f: 'trolley', p: [27, -36, 556.5], text: 'sheave B (to the dead end)', dx: 200, dy: -70},
      {f: 'spreader', p: [0, -36, 42], text: 'spreader sheave (608)', dx: 220, dy: 30},
      {p: [100, -36, 570], text: 'from the drum', dx: -40, dy: -80},
      {p: [600, -36, 570], text: 'to the boom tip', dx: 40, dy: -80}]},

  {id: 'spreader', title: '4. Spreader: servo twistlocks, LOCKED', sub: 'The MG996R turns both twistlocks 90 deg through parallelogram links: they hook under the slots in the container roof.',
    set: {g: 250, t: T, h: 300, carry: true, lk: 1}, p: [TX + 190, -230, 420], t: [TX, 0, 318], fov: 30, labels: [
      {f: 'spreader', p: [0, 6, 45], text: 'MG996R servo (upside down,\nsheave axles above it)', dx: -230, dy: -120},
      {f: 'spreader', p: [3, 52, 9], text: 'crank + link', dx: 170, dy: -90},
      {f: 'spreader', p: [0, -55, 2], text: 'twistlock in the roof slot', dx: -230, dy: 110},
      {f: 'spreader', p: [12, -57, 10], text: 'landed switch (KW12)', dx: -230, dy: 10},
      {f: 'spreader', p: [0, 36, 55], text: 'sheave on a 608', dx: 170, dy: -20},
      {f: 'spreader', p: [15, 72, -10], text: 'guide clip (x4)', dx: 150, dy: 80}]},

  {id: 'twistlock', title: '4a. Twistlock open vs locked (seen from below, container hidden)', sub: 'Open (servo 45 deg): the head lines up with the 6.6 x 12.6 roof slot. Locked (135 deg): turned 90 deg, it hooks under the roof.',
    pair: [{lk: 0}, {lk: 1}], set: {g: 250, t: T, h: 300, carry: false}, look: ['yard'], mode: 'hide', p: [TX + 20, -95, 190], t: [TX, -50, 300], fov: 24, labels: [
      {f: 'spreader', p: [0, -55, -4], text: 'twistlock head', dx: -150, dy: 140}]},

  {id: 'encoder', title: '5. Encoder on every TT motor', sub: 'A 20-slot printed disc on the 2nd motor shaft passes an LM393 slot sensor: 40 counts per turn on CHANGE. The firmware closes a PI position loop with it.',
    set: {g: 250, t: T, h: 300}, look: ['legs', 'portal', 'ties', 'girders'], mode: 'hide', p: [85, -120, 175], t: [150, -5, 85], fov: 28, labels: [
      {p: [155.7, 8, 95.6], text: '20-slot encoder disc', dx: 150, dy: -100},
      {p: [155.7, -19.5, 105], text: 'LM393 slot sensor board', dx: -220, dy: -110},
      {p: [110, 5, 80], text: 'TT motor (gearbox under the plate)', dx: -120, dy: 150},
      {p: [155.7, 0, 56.5], text: 'output shaft -> capstan', dx: 150, dy: 110}]}
];
