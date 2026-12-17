function r = dragondog_gait_check(v, g, N, P, n)
%DRAGONDOG_GAIT_CHECK Static check of one gait cycle (port of gait.analyse in Python).
%   v = [vx vy wz] (mm/s, mm/s, deg/s), g = gait struct, N = 4x3 nominal feet, n = samples per cycle (default 600).
%   r.margin   minimum static stability margin (mm, positive = stable; -Inf if two legs are up at once)
%   r.reach    all targets reachable;  r.limits  all joint angles inside P.lim
%   r.qmin, r.qmax  joint ranges (deg);  r.wmax  peak joint speeds (deg/s)
%   r.tau      peak static joint torques (N m) with the real support-load share;  r.fmax  peak foot force (N)
if nargin < 4, P = dragondog_params(); end
if nargin < 5, n = 600; end
W = P.mass * P.g;
r = struct('margin', Inf, 'reach', true, 'limits', true, 'qmin', Inf(1,3), 'qmax', -Inf(1,3), 'wmax', zeros(1,3), ...
           'tau', zeros(1,3), 'fmax', 0);
qp = [];
for i = 0:n
    t = g.T * i / n;
    [pf, sw] = dragondog_gait_feet(t, v, g, N);
    if sum(sw) <= 1
        r.margin = min(r.margin, dragondog_support_margin(pf, sw, P.com));
        f = dragondog_foot_forces(pf, sw, P.com, W);
    else
        r.margin = -Inf; f = zeros(1, 4);
    end
    q = zeros(4, 3);
    for leg = 1:4
        [q(leg, :), ok] = dragondog_ik(leg, pf(leg, :), P);
        if any(isnan(q(leg, :))), r.reach = false; return; end
        r.limits = r.limits && ok;
        J = dragondog_jacobian(leg, q(leg, :), P);
        r.tau = max(r.tau, abs(J' * [0; 0; -f(leg)])' / 1000);
    end
    r.fmax = max(r.fmax, max(f));
    r.qmin = min(r.qmin, min(q)); r.qmax = max(r.qmax, max(q));
    if ~isempty(qp), r.wmax = max(r.wmax, max(abs(q - qp)) / (g.T / n)); end
    qp = q;
end
end
