function [p, T] = dragondog_fk(leg, q, P)
%DRAGONDOG_FK Foot position of one leg in the body frame.
%   [p, T] = dragondog_fk(leg, q, P)
%   leg : 1..4 (FL FR RL RR)    q : [theta1 theta2 theta3] in degrees
%   p   : [x y z] foot centre, body frame (mm)
%   T   : 4x4x5 frames {hip, after abduction, thigh root, knee, foot} in the body frame
%   theta1 + = foot away from body sagittal plane, theta2 + = thigh swings BACKWARD,
%   theta3 = knee (0 straight, negative flexed, knee points BACKWARD). Same meaning on every leg (stage 4:
%   front and rear legs are the same mechanism shifted along X, so all knees point backward).
if nargin < 3, P = dragondog_params(); end
s = P.sign(leg, :);
t = deg2rad(q(:)');
M = diag([-1 s(2) 1 1]);                      % leg-plane frame (u backward) -> body frame
H = [eye(3) [s(1)*P.XH; s(2)*P.YA; P.ZA]; 0 0 0 1];
Rx = @(a) [1 0 0 0; 0 cos(a) -sin(a) 0; 0 sin(a) cos(a) 0; 0 0 0 1];
Ryn = @(a) [cos(a) 0 -sin(a) 0; 0 1 0 0; sin(a) 0 cos(a) 0; 0 0 0 1];   % rotation about -Y
Tr = @(x, y, z) [eye(3) [x; y; z]; 0 0 0 1];
F0 = eye(4);
F1 = Rx(t(1));
F2 = F1 * Tr(0, P.L1, 0) * Ryn(t(2));
F3 = F2 * Tr(0, 0, -P.L2) * Ryn(t(3));
F4 = F3 * Tr(0, 0, -P.L3);
T = zeros(4, 4, 5);
F = {F0, F1, F2, F3, F4};
for k = 1:5
    T(:, :, k) = H * M * F{k} * M;            % conjugate by the mirror so frames stay right-handed
end
p = T(1:3, 4, 5)';
end
