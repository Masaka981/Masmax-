function [pf, swing, ys] = dragondog_gait_feet(t, v, g, N)
%DRAGONDOG_GAIT_FEET Body-frame foot targets of all four legs at time t (stateless; port of gait.feet in Python).
%   v = [vx vy wz] body twist (mm/s, mm/s, deg/s), g = gait struct (P.creep or P.trot), N = 4x3 nominal feet
%   (dragondog_fk of the stance pose). Returns pf (4x3, rows FL FR RL RR), swing (1x4 logical), ys (body sway, mm).
%   Stance (progress w 0->1): p = N + d (1/2 - w)
%   Swing  (progress u 0->1): p = N - d/2 + d c(u) + [0 0 h (1 - cos 2 pi u)/2],  c(u) = u - sin(2 pi u)/(2 pi)
%   d = [vx - wz N_y, vy + wz N_x] * beta * T  (beta = 1 - s, wz in rad/s)
beta = 1 - g.s;
phi = mod(t / g.T, 1);
ys = 0; if g.sway > 0, ys = dragondog_sway(phi, g); end
wz = v(3) * pi / 180;
pf = zeros(4, 3); swing = false(1, 4);
for leg = 1:4
    n = N(leg, :);
    d = [v(1) - wz * n(2), v(2) + wz * n(1)] * beta * g.T;
    psi = mod(phi - g.lift(leg), 1);
    if psi > 1 - 1e-9, psi = 0; end           % phase tolerance: never two legs up at a shared boundary
    if psi < g.s - 1e-9
        u = psi / g.s; c = u - sin(2 * pi * u) / (2 * pi);
        p = [n(1:2) - d / 2 + d * c, n(3) + g.h * (1 - cos(2 * pi * u)) / 2];
        swing(leg) = true;
    else
        w = max(0, psi - g.s) / (1 - g.s);
        p = [n(1:2) + d * (0.5 - w), n(3)];
    end
    pf(leg, :) = p - [0 ys 0];          % the body moves by +ys, so every foot moves by -ys in the body frame
end
end
