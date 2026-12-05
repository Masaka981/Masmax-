function [pts, theta, psi] = dragondog_tail(d_up, d_left, P)
%DRAGONDOG_TAIL Continuum-tail kinematics (same model as kinematics.tail_joint_angles / tail_fk in Python).
%   d_up, d_left : cable displacement (mm) of the up and left cables (+ = pulled in; opposite cable pays out)
%   pts   : (N+1)x3 body-frame positions of joints 0..N (row N+1 = distal end of the last segment)
%   theta : 1xN joint bends (deg), psi : common bend direction (deg; 0 up, 90 left, 180 down, 270 right)
%   Joint k bends in proportion to w_k = q^(-3k) (cable moment ~ d, TPU core stiffness ~ d^4: tip-first curl)
%   until it reaches its wedge stop; the cable displacement is sum r_k * theta_k with r_k = rc * d0 * q^k.
%   Servo: d = drum_r * (servo_deg - 90) * pi/180.
if nargin < 3, P = dragondog_params(); end
T = P.tail; N = T.n;
r = T.rc * T.d0 * T.q.^(0:N-1);
w = T.q.^(-3*(0:N-1));
stop = deg2rad(T.stop);
d = hypot(d_up, d_left);
psi = mod(atan2d(d_left, d_up), 360);
if d < 1e-12
    th = zeros(1, N);
elseif d >= sum(r) * stop
    th = stop * ones(1, N);
else
    lo = 0; hi = stop / min(w);
    for it = 1:80
        sm = (lo + hi) / 2;
        if sum(r .* min(stop, sm * w)) < d, lo = sm; else, hi = sm; end
    end
    th = min(stop, lo * w);
end
theta = rad2deg(th);
a = deg2rad(T.angle);
dv = [-cos(a) 0 sin(a)]; n = [sin(a) 0 cos(a)]; lf = [0 1 0];
b = cosd(psi) * n + sind(psi) * lf;
ax = cross(dv, b);
p = [-T.x0 - T.base_l, 0, T.z];
pts = zeros(N + 1, 3); pts(1, :) = p;
for k = 1:N
    t = th(k);
    dv = dv * cos(t) + cross(ax, dv) * sin(t) + ax * dot(ax, dv) * (1 - cos(t));
    p = p + T.l0 * T.q^(k-1) * dv;
    pts(k + 1, :) = p;
end
end
