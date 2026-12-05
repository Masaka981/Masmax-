function P = dragondog_params()
%DRAGONDOG_PARAMS Geometry and limits of the DragonDog 3-DOF legs (mm, deg).
%   Generated from cad/dragondog/params.py - regenerate rather than hand-edit.
%   Body frame: X forward, Y left, Z up; origin on the body centreline at the
%   underside of the hip stations.
P.L1 = 56.400;   % lateral hip link: abduction axis -> leg plane (along hip-pitch axis)
P.L2 = 75.000;   % thigh: hip-pitch axis -> knee axis
P.L3 = 80.000;   % shank: knee axis -> foot centre (PROVISIONAL until measured)
P.foot_radius = 10.000;
P.XH = 183.250;  % |x| of the hip-pitch axes
P.YA = 33.000;  % |y| of the abduction axes
P.ZA = 20.000;  % z of the abduction & hip-pitch axes
P.beta = 175.000;  % knee parallelogram: shank crank angle from shank axis
% leg order: 1 FL, 2 FR, 3 RL, 4 RR ; signs [sx sy]
P.legs = {'FL','FR','RL','RR'};
P.sign = [1 1; 1 -1; -1 1; -1 -1];
% joint limits [min max] (deg), from the CAD collision sweep (out/joint_limits.md)
P.lim = [-35 25; -45 105; -130 -20];
P.home  = [0.0 35.0 -80.0];   % CAD reference pose
P.stand = [-12 30 -60];                % recommended standing pose (lower servo torque)
% head (2 x SG90): yaw about +Z through x = neck_x, pitch (+ = nose up) about Y through (pitch_x, pitch_z)
P.neck_x = 150.0; P.pitch_x = 164.0; P.pitch_z = 128.0;
P.head_lim = [-45 45; -30 25];         % [yaw; pitch], verified by the CAD sweep (out/joint_limits.md)
end
