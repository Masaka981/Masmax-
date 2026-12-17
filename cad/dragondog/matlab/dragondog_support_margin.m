function m = dragondog_support_margin(pf, swing, com)
%DRAGONDOG_SUPPORT_MARGIN Static stability margin (mm): distance from the centre-of-mass projection COM = [x y] to the
%   nearest edge of the support polygon of the stance feet (positive = inside, stable). pf: 4x3 feet (FL FR RL RR).
order = [1 2 4 3];                         % FL FR RR RL: convex order around the body
idx = order(~swing(order));
if numel(idx) < 3, m = -Inf; return; end
pts = pf(idx, 1:2); n = size(pts, 1);
A = 0;
for i = 1:n, j = mod(i, n) + 1; A = A + pts(i,1) * pts(j,2) - pts(j,1) * pts(i,2); end
sg = sign(A); m = Inf;
for i = 1:n
    j = mod(i, n) + 1; e = pts(j, :) - pts(i, :);
    d = sg * (e(1) * (com(2) - pts(i,2)) - e(2) * (com(1) - pts(i,1))) / norm(e);
    m = min(m, d);
end
end
