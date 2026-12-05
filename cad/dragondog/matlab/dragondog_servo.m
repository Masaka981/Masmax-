function s = dragondog_servo(q, dirs, offs, P)
%DRAGONDOG_SERVO Logical joint angles [deg] -> servo commands [deg, 90 = neutral].
%   dirs/offs: 1x3 direction (+1/-1) and trim per joint, from calibration.
%   Servo 2 is neutral at theta2 = 40 deg (HOME). Servo 3 drives a 1:1 parallelogram mounted on the
%   thigh, so it is linear in theta3: crank angle psi = theta3 + beta, neutral at psi = 90 deg.
if nargin < 2 || isempty(dirs), dirs = [1 1 1]; end
if nargin < 3 || isempty(offs), offs = [0 0 0]; end
if nargin < 4, P = dragondog_params(); end
psi = q(3) + P.beta;
s = [90 + dirs(1) * q(1) + offs(1), ...
     90 + dirs(2) * (q(2) - 40) + offs(2), ...
     90 + dirs(3) * (psi - 90) + offs(3)];
end
