% SIM_WHOLE_DOG  DragonDog: kinematic + static simulation of the WHOLE robot walking in the creep gait.
%   Runs in MATLAB (R2016b or newer, no toolboxes) and GNU Octave 6+. Figures are saved to ./figs.
%   The body follows a twist v = [vx vy wz]; each foot target comes from dragondog_gait_feet (stateless), the joint
%   angles from the closed-form IK of every leg. The script checks:
%     - stance feet stay fixed on the ground (world frame) -> the gait equations are consistent
%     - static stability margin of the support polygon, foot forces and joint torques with the real load share
%     - joint limits and joint speeds; a table of all motion cases (forward, backward, sideways, turn, ...)
clear; close all;
P = dragondog_params();
SAVE = true; FIGDIR = 'figs'; ANIMATE = false;       % ANIMATE = true: live 3-D animation in MATLAB
if SAVE && ~exist(FIGDIR, 'dir'), mkdir(FIGDIR); end
if exist('OCTAVE_VERSION', 'builtin'), set(0, 'defaultfigurevisible', 'off'); ANIMATE = false; end
savefig = @(f, name) print(f, '-dpng', '-r110', fullfile(FIGDIR, [name '.png']));
g = P.creep; N = dragondog_walk_feet(P); W = P.mass * P.g;
names = P.legs;

% ---------------------------------------------------------------- 1. walk two cycles forward
v = [30 0 0]; dt = 0.02; t = 0:dt:2 * g.T; nt = numel(t);
pose = zeros(nt, 4);                         % body origin x y z, yaw (deg), world frame
Q = zeros(4, 3, nt); FW = zeros(4, 3, nt); SW = false(nt, 4); M = nan(nt, 1); FZ = zeros(nt, 4); TAU = zeros(4, 3, nt);
x = 0; y = 0; yaw = 0; zb = -N(1, 3);        % body origin height: foot centres on z = 0
for k = 1:nt
    [pf, sw, ys] = dragondog_gait_feet(t(k), v, g, N);
    R = [cosd(yaw) -sind(yaw) 0; sind(yaw) cosd(yaw) 0; 0 0 1];
    o = [x; y; zb] + R * [0; ys; 0];         % body origin incl. the lateral sway
    pose(k, :) = [o' yaw];
    SW(k, :) = sw;
    if sum(sw) <= 1
        M(k) = dragondog_support_margin(pf, sw, P.com);
        FZ(k, :) = dragondog_foot_forces(pf, sw, P.com, W);
    end
    for leg = 1:4
        Q(leg, :, k) = dragondog_ik(leg, pf(leg, :), P);
        FW(leg, :, k) = (o + R * pf(leg, :)')';
        J = dragondog_jacobian(leg, Q(leg, :, k), P);
        TAU(leg, :, k) = (J' * [0; 0; -FZ(k, leg)])' / 1000;
    end
    x = x + (cosd(yaw) * v(1) - sind(yaw) * v(2)) * dt;      % integrate the body twist
    y = y + (sind(yaw) * v(1) + cosd(yaw) * v(2)) * dt;
    yaw = yaw + v(3) * dt;
end
slip = 0;                                    % stance feet must not move in the world frame
for leg = 1:4
    st = find(~SW(:, leg));
    for k = 2:numel(st)
        if st(k) == st(k-1) + 1, slip = max(slip, norm(squeeze(FW(leg, :, st(k)) - FW(leg, :, st(k-1))))); end
    end
end
fprintf('whole dog, creep %g mm/s, T = %.1f s, sway %g mm, WALK stance:\n', v(1), g.T, g.sway);
fprintf('  max stance-foot slip in the world frame %.2e mm (0 = consistent gait equations)\n', slip);
fprintf('  min stability margin %.1f mm; peak foot force %.1f N (W/3 = %.1f, W/2 = %.1f)\n', min(M), max(FZ(:)), W/3, W/2);
pk = max(abs(TAU), [], 3);
for leg = 1:4
    fprintf('  %s peak torque %.2f / %.2f / %.2f N m = %.0f / %.0f / %.0f %% of 6 V stall\n', names{leg}, pk(leg, :), ...
            100 * pk(leg, :) / P.stall(2));
end

% ---------------------------------------------------------------- 2. snapshots (3-D)
f1 = figure('Position', [30 30 1400 800]);
ks = round(linspace(1, round(g.T / dt) + 1, 7)); ks = ks(1:6);
for i = 1:6
    k = ks(i); ax = axes('Position', [0.01 + 0.33 * mod(i - 1, 3), 0.52 - 0.48 * floor((i - 1) / 3), 0.32, 0.44]);
    hold(ax, 'on');
    dragondog_draw_robot(ax, Q(:, :, k), pose(k, :), P);
    for leg = find(SW(k, :)), plot3(ax, FW(leg,1,k), FW(leg,2,k), FW(leg,3,k), 'o', 'MarkerSize', 9, ...
            'MarkerEdgeColor', [0.9 0.1 0.1], 'LineWidth', 2); end
    st = find(~SW(k, :)); st = st([1:end 1]);
    ord = [1 2 4 3]; ord = ord(~SW(k, ord)); ord = ord([1:end 1]);
    plot3(ax, squeeze(FW(ord, 1, k)), squeeze(FW(ord, 2, k)), zeros(numel(ord), 1), 'b-', 'LineWidth', 1.2);
    c = pose(k, 1:2) + P.com; plot3(ax, c(1), c(2), 0, 'kx', 'MarkerSize', 10, 'LineWidth', 2);
    axis(ax, 'equal'); grid(ax, 'on'); view(ax, 35, 22);
    xlim(ax, [-360 300]); ylim(ax, [-160 160]); zlim(ax, [0 280]);
    up = names(SW(k, :)); if isempty(up), up = {'none'}; end
    title(ax, sprintf('t = %.2f s, leg up: %s, margin %.0f mm', t(k), strjoin(up, ','), M(k)));
end
if SAVE, savefig(f1, 'whole_dog_snapshots'); end

% ---------------------------------------------------------------- 3. top view: footprints, support polygons, CoM
f2 = figure('Position', [30 30 1200 520]); hold on; axis equal; grid on;
cols = [0.85 0.33 0.10; 0.00 0.45 0.74; 0.47 0.67 0.19; 0.49 0.18 0.56];
for leg = 1:4
    st = ~SW(:, leg);
    plot(squeeze(FW(leg, 1, st)), squeeze(FW(leg, 2, st)), 's', 'Color', cols(leg, :), 'MarkerFaceColor', cols(leg, :));
    plot(squeeze(FW(leg, 1, :)), squeeze(FW(leg, 2, :)), '-', 'Color', cols(leg, :));
end
plot(pose(:, 1) + P.com(1), pose(:, 2) + P.com(2), 'k-', 'LineWidth', 2);
for frac = [1 3 7 9] / 12
    k = round(frac * round(g.T / dt)) + 1; ord = [1 2 4 3]; ord = ord(~SW(k, ord)); ord = ord([1:end 1]);
    plot(squeeze(FW(ord, 1, k)), squeeze(FW(ord, 2, k)), '--', 'Color', [0.4 0.4 0.4]);
    plot(pose(k, 1) + P.com(1), pose(k, 2) + P.com(2), 'ko', 'MarkerFaceColor', 'y');
end
xlabel('x world (mm)'); ylabel('y world (mm)');
legend('FL footholds', 'FL foot path', 'FR footholds', 'FR foot path', 'RL footholds', 'RL foot path', ...
       'RR footholds', 'RR foot path', 'CoM path (sway)', 'support triangle', 'Location', 'eastoutside');
title('Top view: footholds, foot paths, body sway and support triangles (mid-swing of each leg)');
if SAVE, savefig(f2, 'whole_dog_topview'); end

% ---------------------------------------------------------------- 4. stability margin + gait diagram
f3 = figure('Position', [30 30 1100 520]);
subplot(2, 1, 1); plot(t, M, 'LineWidth', 1.5); hold on; grid on; plot(t([1 end]), [0 0], 'r--');
ylabel('margin (mm)'); title('Static stability margin (distance of the CoM to the support-polygon edge)');
subplot(2, 1, 2); hold on;
for leg = 1:4
    on = SW(:, leg)'; d = diff([0 on 0]); a = find(d == 1); b = find(d == -1) - 1;
    for j = 1:numel(a), patch(t([a(j) b(j) b(j) a(j)]), leg + [-0.35 -0.35 0.35 0.35], cols(leg, :), 'EdgeColor', 'none'); end
end
set(gca, 'YTick', 1:4, 'YTickLabel', names, 'YDir', 'reverse'); xlim(t([1 end])); ylim([0.4 4.6]); grid on;
xlabel('t (s)'); title('Gait diagram (bars = leg in the air): RL, FL, shift, RR, FR, shift');
if SAVE, savefig(f3, 'whole_dog_margin_gait'); end

% ---------------------------------------------------------------- 5. joints and torques of all legs
f4 = figure('Position', [30 30 1200 700]);
jn = {'\theta_1 abduction (deg)', '\theta_2 hip pitch (deg)', '\theta_3 knee (deg)'};
for j = 1:3
    subplot(2, 3, j); hold on; grid on;
    for leg = 1:4, plot(t, squeeze(Q(leg, j, :)), 'Color', cols(leg, :), 'LineWidth', 1.3); end
    plot(t([1 end]), P.lim(j, 1) * [1 1], 'r--', t([1 end]), P.lim(j, 2) * [1 1], 'r--');
    title(jn{j}); xlabel('t (s)'); if j == 1, legend(names{:}, 'Location', 'northeast'); end
    subplot(2, 3, 3 + j); hold on; grid on;
    for leg = 1:4, plot(t, squeeze(TAU(leg, j, :)), 'Color', cols(leg, :), 'LineWidth', 1.3); end
    plot(t([1 end]), 0.5 * P.stall(2) * [1 1], 'r--', t([1 end]), -0.5 * P.stall(2) * [1 1], 'r--');
    title('static torque (N m), red: 50 % of 6 V stall'); xlabel('t (s)');
end
if SAVE, savefig(f4, 'whole_dog_joints_torques'); end

% ---------------------------------------------------------------- 6. all motion cases, WALK vs STAND stance
cases = {'forward 30 mm/s', [30 0 0]; 'backward 30 mm/s', [-30 0 0]; 'sideways left 10 mm/s', [0 10 0]; ...
         'sideways right 10 mm/s', [0 -10 0]; 'turn left 5 deg/s', [0 0 5]; 'walk + turn 20 mm/s, 4 deg/s', [20 0 4]; ...
         'step in place', [0 0 0]};
Ns = zeros(4, 3); for leg = 1:4, Ns(leg, :) = dragondog_fk(leg, P.stand, P); end
fprintf('\n%-30s | %-40s | %s\n', 'case', 'WALK: margin, peak torque % 6 V, speed', 'STAND: margin, peak torque %');
pw = zeros(size(cases, 1), 2);
for c = 1:size(cases, 1)
    a = dragondog_gait_check(cases{c, 2}, g, N, P, 300); b = dragondog_gait_check(cases{c, 2}, g, Ns, P, 300);
    pw(c, :) = [100 * max(a.tau) / P.stall(2), 100 * max(b.tau) / P.stall(2)];
    fprintf('%-30s | %5.1f mm %4.0f %% %4.0f deg/s lim %d     | %5.1f mm %4.0f %% lim %d\n', cases{c, 1}, ...
            a.margin, pw(c, 1), max(a.wmax), a.limits, b.margin, pw(c, 2), b.limits);
end
f5 = figure('Position', [30 30 1100 450]);
bar(pw); grid on; hold on; plot([0.5 size(cases, 1) + 0.5], [50 50], 'r--', 'LineWidth', 1.5);
set(gca, 'XTick', 1:size(cases, 1), 'XTickLabel', cases(:, 1), 'XTickLabelRotation', 20); ylabel('peak static torque, % of 6 V stall');
legend('WALK stance', 'STAND stance', '50 % guideline', 'Location', 'northeast');
title(sprintf('Creep gait at %.2f kg: worst joint of all four legs per motion case', P.mass));
if SAVE, savefig(f5, 'whole_dog_cases'); end

% ---------------------------------------------------------------- 7. optional live animation (MATLAB)
if ANIMATE
    fa = figure('Position', [100 100 900 600]); ax = axes(fa);
    for k = 1:2:nt
        cla(ax); dragondog_draw_robot(ax, Q(:, :, k), pose(k, :), P); axis(ax, 'equal'); grid(ax, 'on');
        view(ax, 35, 22); xlim(ax, [-400 600]); ylim(ax, [-250 250]); zlim(ax, [0 300]); drawnow;
    end
end
