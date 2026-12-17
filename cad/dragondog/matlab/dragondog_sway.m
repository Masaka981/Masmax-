function ys = dragondog_sway(phi, g)
%DRAGONDOG_SWAY Lateral body shift (mm, + = left) of the creep gait at phase phi (0..1), amplitude g.sway.
%   Left legs (RL, FL) swing in [0, 2/6): body to the right (-A). Right legs (RR, FR) swing in [3/6, 5/6): body to
%   the left (+A). The shift happens in the two 4-foot phases with a smoothstep 3x^2 - 2x^3.
A = g.sway; phi = mod(phi, 1);
ss = @(x) min(max(x, 0), 1).^2 .* (3 - 2 * min(max(x, 0), 1));
ys = zeros(size(phi));
k = phi < 2/6;                 ys(k) = -A;
k = phi >= 2/6 & phi < 3/6;    ys(k) = -A + 2 * A * ss((phi(k) - 2/6) * 6);
k = phi >= 3/6 & phi < 5/6;    ys(k) = A;
k = phi >= 5/6;                ys(k) = A - 2 * A * ss((phi(k) - 5/6) * 6);
end
