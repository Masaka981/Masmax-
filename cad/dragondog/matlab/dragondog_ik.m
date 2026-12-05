function [q, ok] = dragondog_ik(leg, p, P)
%DRAGONDOG_IK Joint angles [deg] that place the foot of LEG at body-frame point P.
%   Knee-flexed branch (theta3 <= 0), foot below the hip-pitch axis.
%   ok = false if out of reach or outside the joint limits (q is still returned when reachable).
if nargin < 3, P = dragondog_params(); end
s = P.sign(leg, :);
x = -(p(1) - s(1) * P.XH);                % u: backward from the hip axis
y = s(2) * (p(2) - s(2) * P.YA);
z = p(3) - P.ZA;
q = [NaN NaN NaN]; ok = false;
d2 = y^2 + z^2;
if d2 < P.L1^2, return; end
v = sqrt(d2 - P.L1^2);
t1 = atan2(z, y) - atan2(-v, P.L1);
t1 = mod(t1 + pi, 2*pi) - pi;
c3 = (x^2 + v^2 - P.L2^2 - P.L3^2) / (2 * P.L2 * P.L3);
if abs(c3) > 1, return; end
t3 = -acos(c3);
t2 = atan2(x, v) - atan2(P.L3 * sin(t3), P.L2 + P.L3 * cos(t3));
q = rad2deg([t1 t2 t3]);
ok = all(q >= P.lim(:, 1)' - 1e-6) && all(q <= P.lim(:, 2)' + 1e-6);
end
