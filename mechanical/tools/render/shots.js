// Labelled close-ups of every motion mechanism (crane frame: X across the
// quay, Y along the rails relative to the crane centre, Z up; mm).
// set: crane state; look/mode: parts to hide or ghost; p/t: camera position/target.
const T = 321;   // trolley position used for the close-ups (quay lane 2)
module.exports = [
  {id: 'overview', title: 'PORT-CRANE: mechanical assembly', sub: 'Yellow/blue = 3D-printed PETG  ·  grey = 2020/2040 V-slot  ·  black = NEMA17, GT2 belt, switches',
    set: {g: 227, t: T, h: 300, carry: true, mag: true}, p: [1500, -980, 1180], t: [300, 0, 235], fov: 30, labels: [
      {p: [137, -20, 120], text: 'Gantry drive (x2)\nGT2 omega + NEMA17 per rail', dx: -150, dy: 230},
      {p: [200, -125, 64], text: 'Bogies (x4)\n4 mini V-wheels each', dx: -200, dy: 20},
      {p: [T, 0, 530], text: 'Trolley\nV-wheels on the 2040 boom', dx: 170, dy: -60},
      {p: [-55, 40, 438], text: 'Hoist\nNEMA17 + worm 1:20 + drum', dx: -30, dy: 150},
      {p: [T, 0, 320], text: 'Spreader\nelectromagnet + landed switch', dx: 300, dy: 150},
      {p: [500, 0, 560], text: 'Boom hangers (x2)', dx: 230, dy: -10},
      {p: [790, 25, 515], text: 'Boom tip: belt idler\n+ rope dead-ends', dx: 70, dy: 150}]},

  {id: 'gantry', title: '1. Gantry travel: GT2 "omega" drive', sub: 'The belt is fixed at both rail ends; the motor pulls itself along it. Two identical drives, one per rail, in step.',
    set: {g: 227, t: T, h: 300}, p: [-60, -310, 250], t: [160, 0, 76], fov: 28, labels: [
      {p: [137, 0, 112], text: 'NEMA17, shaft down\n(slotted: belt tension)', dx: -60, dy: -120},
      {p: [137, -6, 70], text: 'GT2 20T pulley', dx: -200, dy: 40},
      {p: [159, -25, 70], text: '2 smooth idlers\nwrap the belt 150° round the pulley', dx: -150, dy: 130},
      {p: [166, -120, 70], text: 'GT2 belt fixed along the rail', dx: -110, dy: 80},
      {p: [150, 20, 86], text: 'omega_mount (printed)', dx: 160, dy: -120},
      {p: [200, -125, 64], text: 'bogie (printed)\nrides the 2020 rail', dx: 190, dy: 50},
      {p: [200, -60, 87], text: '2020 sill joins\nthe two bogies', dx: 230, dy: -40}]},

  {id: 'omega_top', title: '1a. Omega belt path (motor and plate hidden)', sub: 'Pulley turns  ->  the loop shortens on one side and lengthens on the other  ->  the gantry moves. 1 rev = 40 mm.',
    set: {g: 227, t: T, h: 300}, look: ['omega_mount', 'gantry_motor', 'legs', 'portal', 'boom', 'boom_hanger', 'hoist_frame', 'trolley_motor_mount', 'hoist_motor', 'trolley_motor', 'trolley_plate', 'trolley_yoke', 'spreader', 'container40', 'yard'], mode: 'hide',
    p: [150, -20, 360], t: [165, 6, 70], fov: 30, labels: [
      {p: [137, 0, 72], text: 'motor pulley (20T)', dx: -230, dy: -30},
      {p: [159, -25, 72], text: 'idler', dx: 120, dy: 60},
      {p: [159, 25, 72], text: 'idler', dx: 120, dy: -60},
      {p: [166, -80, 72], text: 'to the clamp at the -Y rail end', dx: 130, dy: -20},
      {p: [166, 80, 72], text: 'to the clamp at the +Y rail end', dx: 130, dy: 20},
      {p: [200, 0, 60], text: '2020 rail (fixed to the deck)', dx: 160, dy: 0}]},

  {id: 'bogie', title: '1b. Bogie: four V-wheels in the rail grooves', sub: 'Inner wheels on fixed spacers, outer wheels on eccentric spacers: turn them to remove all play. The land -Y bogie carries the home switch.',
    set: {g: -23, t: T, h: 300}, p: [345, -275, 155], t: [205, -150, 62], fov: 28, labels: [
      {p: [219.85, -100, 52], text: 'V-wheel on an eccentric spacer\n(adjust preload)', dx: 120, dy: 120},
      {p: [190, -100, 47], text: 'V-wheel, fixed 6.35 spacer', dx: -170, dy: 150},
      {p: [218.5, -155, 78], text: 'gantry home switch (KW12)', dx: 90, dy: -110},
      {p: [214, -168, 84], text: 'striker tab on the rail-end belt clamp', dx: -150, dy: -150},
      {p: [200, -95, 80], text: 'sill sits in the U-channel\n(2 x M5 + T-nuts)', dx: 230, dy: -40}]},

  {id: 'trolley', title: '2. Trolley travel: belt loop along the boom', sub: 'Both belt ends are clamped to the trolley; the motor at the boom root and an idler at the tip close the loop.',
    set: {g: 227, t: T, h: 300}, look: ['trolley_plate'], mode: 'ghost', p: [510, 340, 670], t: [T, 0, 492], fov: 30, labels: [
      {p: [T - 25, 0, 529.85], text: 'top V-wheels (fixed)', dx: -200, dy: -60},
      {p: [T + 25, 0, 470.15], text: 'bottom V-wheels (eccentric)', dx: 170, dy: 60},
      {p: [T - 38, 28, 504], text: 'belt clamp (teeth + zip tie)', dx: -220, dy: 70},
      {p: [T + 60, 25.5, 516.7], text: 'return run (free)', dx: 120, dy: -80},
      {p: [T, 11, 470], text: 'trolley_plate (ghosted)\n6 mm, on the +Y face', dx: 210, dy: -70},
      {p: [T + 21, 30, 440], text: 'rope sheaves (x4) in the yoke', dx: 150, dy: 40},
      {p: [T - 40, 20, 472], text: 'trolley home switch', dx: -210, dy: 120}]},

  {id: 'trolley_drive', title: '2a. Trolley motor at the boom root', sub: 'Motor slides in the slots to tension the belt. Its plate also carries the belt up to the return run.',
    set: {g: 227, t: 120, h: 300}, look: ['trolley_motor_mount', 'trolley_motor', 'hoist_motor'], mode: 'ghost', p: [-10, 215, 620], t: [-72, 20, 503], fov: 30, labels: [
      {p: [-85, 55, 531], text: 'trolley NEMA17', dx: -160, dy: -90},
      {p: [-85, 25.5, 510], text: 'GT2 20T pulley', dx: -180, dy: 90},
      {p: [-40, 25.5, 504], text: 'lower run -> trolley', dx: 120, dy: 110},
      {p: [-40, 25.5, 516.7], text: 'upper (return) run', dx: 140, dy: -60},
      {p: [-90, 13, 480], text: 'trolley_motor_mount (printed)', dx: -230, dy: 120},
      ]},

  {id: 'tip', title: '2b. Boom tip: belt idler and rope dead-ends', sub: 'Slide the idler axle in its slot to tension the trolley belt. The two hoist ropes are tied off on the posts.',
    set: {g: 227, t: 600, h: 300}, p: [930, 230, 600], t: [790, 0, 495], fov: 30, labels: [
      {p: [800, 25.5, 510.8], text: 'idler, axle in a tension slot', dx: 140, dy: -90},
      {p: [789, 30, 448], text: 'rope dead-end (+Y)', dx: 150, dy: 60},
      {p: [789, -30, 448], text: 'rope dead-end (-Y)', dx: -170, dy: 110},
      {p: [783, 0, 500], text: 'boom_tip_bracket (printed)\n2 x M5 into the 2040 end', dx: -240, dy: -110}]},

  {id: 'hoist', title: '3. Hoist: worm 1:20 + rope drum', sub: 'Self-locking worm: the load cannot drive the motor, so the spreader stays put when power is off.',
    set: {g: 227, t: 200, h: 300}, look: ['trolley_motor', 'hoist_motor', 'trolley_motor_mount'], mode: 'ghost', p: [45, 175, 350], t: [-62, 35, 447], fov: 31, labels: [
      {p: [-80, 57, 440], text: 'hoist NEMA17 behind its slotted plate\n(slide to set the worm mesh)', dx: -380, dy: -260},
      {p: [-55, 57, 460], text: 'steel worm, module 1', dx: 200, dy: -60},
      {p: [-55, 61, 427], text: 'worm wheel, 20 teeth', dx: 230, dy: 60},
      {p: [-55, 30, 448], text: 'drum Ø20, two rope\ncompartments', dx: 260, dy: 190},
      {p: [-55, -47, 438], text: '608 bearings in the cheeks', dx: -60, dy: 150},
      {p: [10, -30, 448], text: 'rope to trolley sheave A', dx: 80, dy: 120},
      {p: [-60, 0, 474], text: 'hoist_frame (printed)', dx: -260, dy: 60}]},

  {id: 'reeving', title: '3a. Rope reeving: 2 ropes x 2 falls', sub: 'drum -> trolley sheave A -> spreader sheave -> trolley sheave B -> tied at the boom tip. Moving the trolley does not lift the load.',
    set: {g: 227, t: T, h: 300}, look: ['trolley_plate', 'trolley_yoke', 'boom_hanger'], mode: 'ghost', p: [T - 40, -620, 420], t: [T - 10, 0, 400], fov: 30, labels: [
      {p: [T - 21, -30, 440], text: 'sheave A (from the drum)', dx: -240, dy: -90},
      {p: [T + 21, -30, 440], text: 'sheave B (to the dead end)', dx: 200, dy: -90},
      {p: [T, -30, 322], text: 'spreader sheave Ø25.6:\nfalls hang vertical', dx: 220, dy: 40},
      {p: [T - 12.8, -30, 370], text: 'falls: 2 per rope', dx: -200, dy: 30},
      {p: [100, -30, 448], text: 'from the drum', dx: -40, dy: -80},
      {p: [600, -30, 448], text: 'to the boom tip', dx: 40, dy: -80}]},

  {id: 'spreader', title: '4. Spreader: electromagnet + landed switch', sub: 'The magnet grips a steel washer in the container roof; the switch says when the spreader is sitting on a box.',
    set: {g: 227, t: T, h: 300, carry: true, mag: true}, p: [455, -190, 405], t: [T, 0, 322], fov: 30, labels: [
      {p: [T, 0, 308], text: 'P20/15 electromagnet\n(12 V, in the pocket)', dx: -230, dy: 130},
      {p: [T, 50, 312], text: 'landed switch (KW12)\nlever through the plate', dx: 150, dy: -120},
      {p: [T, -30, 322], text: 'sheave on a 623 bearing', dx: -220, dy: -60},
      {p: [T, 7.2, 345], text: 'striker for the hoist-top switch', dx: 140, dy: -110},
      {p: [T + 15, -68, 300], text: 'guide clip (x4)', dx: 120, dy: 80},
      {p: [T, -40, 290], text: 'container 40 ft, 1:87 (printed)', dx: -220, dy: 90}]},

  {id: 'hoist_top', title: '4a. Hoist-top limit switch', sub: 'When the spreader rises to h = hTop the striker presses the switch on the trolley yoke: homing reference and over-travel stop.',
    set: {g: 227, t: T, h: 383, carry: false, mag: false}, look: ['trolley_plate'], mode: 'ghost', p: [T + 185, -215, 455], t: [T, 5, 438], fov: 30, labels: [
      {p: [T, 7.2, 449], text: 'hoist-top switch on the yoke', dx: -230, dy: -110},
      {p: [T, 7.2, 432], text: 'striker on the spreader', dx: 170, dy: 80},
      {p: [T - 21, -30, 440], text: 'trolley sheaves', dx: -200, dy: 90}]}
];
