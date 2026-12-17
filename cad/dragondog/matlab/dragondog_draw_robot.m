function h = dragondog_draw_robot(ax, q, pose, P, col)
%DRAGONDOG_DRAW_ROBOT Stick-figure robot: body box, 4 legs (hip - abduction link - thigh - shank), head and tail line.
%   q = 4x3 joint angles (deg), pose = [x y z yaw_deg] of the body frame in the world (z = body origin height).
if nargin < 5, col = [0.85 0.45 0.10]; end
R = [cosd(pose(4)) -sind(pose(4)) 0; sind(pose(4)) cosd(pose(4)) 0; 0 0 1];
o = pose(1:3)';
W = @(p) (R * p(:) + o)';
% body box 280 x 105, z 0 .. 61 (STN_H) (stations underside to top)
bx = [-140 140]; by = [-52.5 52.5]; bz = [0 61];
[X, Y, Z] = ndgrid(bx, by, bz); C = [X(:) Y(:) Z(:)];
E = [1 2; 3 4; 5 6; 7 8; 1 3; 2 4; 5 7; 6 8; 1 5; 2 6; 3 7; 4 8];
hold(ax, 'on');
for e = 1:size(E, 1)
    a = W(C(E(e, 1), :)); b = W(C(E(e, 2), :));
    plot3(ax, [a(1) b(1)], [a(2) b(2)], [a(3) b(3)], '-', 'Color', col, 'LineWidth', 1.5);
end
top = [140 52.5 61; 140 -52.5 61; -140 -52.5 61; -140 52.5 61];
Wt = zeros(4, 3); for k = 1:4, Wt(k, :) = W(top(k, :)); end
patch(ax, Wt(:, 1), Wt(:, 2), Wt(:, 3), col, 'FaceAlpha', 0.25, 'EdgeColor', 'none');
% head (neck -> nose) and tail (straight) as lines
hd = [140 0 40; 160 0 136; 259 0 133]; tl = [-140 0 46; -326 0 46];
hh = zeros(3, 3); for k = 1:3, hh(k, :) = W(hd(k, :)); end
tt = [W(tl(1, :)); W(tl(2, :))];
plot3(ax, hh(:, 1), hh(:, 2), hh(:, 3), '-', 'Color', col, 'LineWidth', 2.5);
plot3(ax, tt(:, 1), tt(:, 2), tt(:, 3), '-', 'Color', col, 'LineWidth', 2.5);
lc = [0.25 0.27 0.30];
for leg = 1:4
    [~, T] = dragondog_fk(leg, q(leg, :), P);
    pts = squeeze(T(1:3, 4, :))';            % hip, abduction end, thigh root, knee, foot
    Pw = zeros(size(pts)); for k = 1:size(pts, 1), Pw(k, :) = W(pts(k, :)); end
    plot3(ax, Pw(:, 1), Pw(:, 2), Pw(:, 3), '-o', 'Color', lc, 'LineWidth', 2, 'MarkerSize', 3, ...
          'MarkerFaceColor', lc);
    plot3(ax, Pw(end, 1), Pw(end, 2), Pw(end, 3), 'ko', 'MarkerFaceColor', 'k', 'MarkerSize', 5);
end
h = ax;
end
