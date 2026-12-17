function P = dragondog_params()
%DRAGONDOG_PARAMS Geometry and limits of the DragonDog 3-DOF legs (mm, deg).
%   Generated from cad/dragondog/params.py - regenerate rather than hand-edit.
%   Body frame: X forward, Y left, Z up; origin on the body centreline at the
%   underside of the hip stations.
P.L1 = 86.400;   % lateral hip link: abduction axis -> leg plane (along hip-pitch axis)
P.L2 = 75.000;   % thigh: hip-pitch axis -> knee axis
P.L3 = 80.000;   % shank: knee axis -> foot centre (PROVISIONAL until measured)
P.foot_radius = 10.000;
P.XH = 132.000;  % |x| of the hip-pitch axes (inside the body length, Go2-style side pods)
P.YA = 33.000;  % |y| of the abduction axes
P.ZA = 20.000;  % z of the abduction & hip-pitch axes
P.beta = 175.000;  % knee parallelogram: shank crank angle from shank axis
% all four knees point backwards: theta2 + = thigh swings back; rear legs = front legs shifted, not mirrored
% leg order: 1 FL, 2 FR, 3 RL, 4 RR ; signs [sx sy]
P.legs = {'FL','FR','RL','RR'};
P.sign = [1 1; 1 -1; -1 1; -1 -1];
% joint limits [min max] (deg), from the CAD collision sweep (out/joint_limits.md)
P.lim = [-40 30; -30 130; -135 -20];
P.home  = [0.0 40.0 -80.0];   % CAD reference pose
P.stand = [-15 40 -80];                % recommended standing pose (lower servo torque)
P.low_load = [-14.7 32.5 -62.7];       % lowest-torque standing pose (mass_budget.py); too extended for turning
P.walk = [20 155];                     % WALK stance (gait.py): foot y outboard of the abduction axis, depth below the hip
                                       % axis (mm) -> feet (+-132, +-53, -135), joints ~(-26.2 34.1 -65.7) deg
% ---- mass and servo (stage 9, out/mass_budget.md) ----
P.mass = 2.983;                        % kg, whole robot (PROV: weigh it)
P.g = 9.81;
P.com = [0 0];                         % mm, centre of mass (x, y) in the body frame (PROV: measure)
P.stall = [0.94 1.08];                 % MG996R stall torque N m at 4.8 V / 6 V (datasheet)
P.speed = [353 428];                   % MG996R no-load speed deg/s at 4.8 V / 6 V (0.17 / 0.14 s per 60 deg)
% ---- gaits (gait.py): lift = lift-off phase per leg [FL FR RL RR], s = swing fraction, sway = lateral body shift
P.creep = struct('T', 3.0, 's', 1/6, 'lift', [1/6 4/6 0 3/6], 'h', 20, 'sway', 24);
P.trot  = struct('T', 0.6, 's', 0.4, 'lift', [0 0.5 0.5 0], 'h', 25, 'sway', 0);
% ---- servo outputs (PROV: calibrate; PCA9685 at 50 Hz) ----
% channel map: FL abd/hip/knee 0-2, FR 3-5, RL 6-8, RR 9-11, head yaw 12, head pitch 13, tail UD 14, tail LR 15
P.chan = [0 1 2; 3 4 5; 6 7 8; 9 10 11];
P.pulse = [500 2500];                  % us at servo 0 / 180 deg (typical MG996R; measure your servos)
% head (2 x SG90): yaw about +Z through x = neck_x, pitch (+ = nose up) about Y through (pitch_x, pitch_z)
P.neck_x = 150.0; P.pitch_x = 164.0; P.pitch_z = 136.0;
P.head_lim = [-45 45; -30 25];         % [yaw; pitch], verified by the CAD sweep (out/joint_limits.md)
% tail (SpiRob-style cable-driven continuum, 10 ball-jointed segments, 4 cables, 2 servos on 12 mm drums)
P.tail.n = 10; P.tail.q = 0.92; P.tail.l0 = 24.0; P.tail.d0 = 26.0; P.tail.stop = 16.0;
P.tail.rc = 0.36; P.tail.z = 46.0; P.tail.base_l = 16.0; P.tail.angle = 0.0; P.tail.drum_r = 12.0;
P.tail.x0 = 140.0;                     % |x| of the rear end-wall face (tail mount seat)
end
