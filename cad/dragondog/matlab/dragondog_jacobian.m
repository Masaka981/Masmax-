function [J, Jq] = dragondog_jacobian(leg, q, P)
%DRAGONDOG_JACOBIAN Analytic 3x3 Jacobian dp/dtheta of the foot of LEG, body frame, in mm/rad.
%   q = [theta1 theta2 theta3] (deg). Leg-plane coordinates (u backward, y outward, z up):
%     u = L2 sin t2 + L3 sin(t2+t3)          v = L2 cos t2 + L3 cos(t2+t3)
%     y = L1 cos t1 + v sin t1               z = L1 sin t1 - v cos t1
%   Jq = d(u,y,z)/d(t1,t2,t3); body frame p = H + diag(-1, sy, 1) (u, y, z)  ->  J = diag(-1, sy, 1) Jq.
%   Static joint torque for a foot force F (N, body frame, force the foot pushes on the ground):
%     tau = J' * F / 1000   [N m]
if nargin < 3, P = dragondog_params(); end
t = q(:)' * pi / 180;
s1 = sin(t(1)); c1 = cos(t(1));
u = P.L2 * sin(t(2)) + P.L3 * sin(t(2) + t(3));
v = P.L2 * cos(t(2)) + P.L3 * cos(t(2) + t(3));
s23 = sin(t(2) + t(3)); c23 = cos(t(2) + t(3));
Jq = [ 0,                     v,         P.L3 * c23;
      -P.L1 * s1 + v * c1,   -u * s1,   -P.L3 * s23 * s1;
       P.L1 * c1 + v * s1,    u * c1,    P.L3 * s23 * c1];
J = diag([-1 P.sign(leg, 2) 1]) * Jq;
end
