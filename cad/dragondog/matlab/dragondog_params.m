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
% head (2 x SG90): yaw about +Z through x = neck_x, pitch (+ = nose up) about Y through (pitch_x, pitch_z)
P.neck_x = 150.0; P.pitch_x = 164.0; P.pitch_z = 136.0;
P.head_lim = [-45 45; -30 25];         % [yaw; pitch], verified by the CAD sweep (out/joint_limits.md)
% tail (SpiRob-style cable-driven continuum, 10 ball-jointed segments, 4 cables, 2 servos on 12 mm drums)
P.tail.n = 10; P.tail.q = 0.92; P.tail.l0 = 24.0; P.tail.d0 = 26.0; P.tail.stop = 16.0;
P.tail.rc = 0.36; P.tail.z = 46.0; P.tail.base_l = 16.0; P.tail.angle = 0.0; P.tail.drum_r = 12.0;
P.tail.x0 = 140.0;                     % |x| of the rear end-wall face (tail mount seat)
end
