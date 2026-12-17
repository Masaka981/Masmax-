% SIM_ONE_LEG  DragonDog: kinematic + static simulation of ONE leg (front-left) over one creep-gait cycle.
%   Runs in MATLAB (R2016b or newer, no toolboxes) and GNU Octave 6+. Figures are saved to ./figs.
%   What it shows:
%     1. Workspace of the leg inside the CAD joint limits (side view and front view).
%     2. Foot trajectory of one creep cycle (30 mm/s): stance line + cycloid swing, stick-figure snapshots.
%     3. Joint angles from the closed-form IK, FK round-trip error, joint limits.
%     4. Joint speeds against the MG996R no-load speed.
%     5. Static joint torques tau = J' F (analytic Jacobian), foot force from the support distribution.
%     6. Servo command angles and PCA9685 pulse counts.
clear; close all;
P = dragondog_params();
SAVE = true; FIGDIR = 'figs';
if SAVE && ~exist(FIGDIR, 'dir'), mkdir(FIGDIR); end
if exist('OCTAVE_VERSION', 'builtin'), set(0, 'defaultfigurevisible', 'off'); end
savefig = @(f, name) print(f, '-dpng', '-r110', fullfile(FIGDIR, [name '.png']));
leg = 1;                                   % 1 FL, 2 FR, 3 RL, 4 RR
g = P.creep; v = [30 0 0];                 % creep gait, 30 mm/s forward
W = P.mass * P.g;                          % robot weight (N)

% ---------------------------------------------------------------- 1. workspace
n = 45; [a2, a3] = meshgrid(linspace(P.lim(2,1), P.lim(2,2), n), linspace(P.lim(3,1), P.lim(3,2), n));
ws = zeros(numel(a2), 3);
for k = 1:numel(a2), ws(k, :) = dragondog_fk(leg, [0 a2(k) a3(k)], P); end
a1 = linspace(P.lim(1,1), P.lim(1,2), 15); wf = [];
for t1 = a1
    for k = 1:5:numel(a2), wf(end+1, :) = dragondog_fk(leg, [t1 a2(k) a3(k)], P); end %#ok<AGROW>
end
N = dragondog_walk_feet(P);                % WALK stance (gait.py)
f1 = figure('Position', [50 50 1100 450]);
subplot(1, 2, 1); plot(ws(:,1), ws(:,3), '.', 'Color', [0.6 0.7 0.9]); hold on; axis equal; grid on;
plot(P.XH, P.ZA, 'k^', 'MarkerFaceColor', 'k'); plot(N(leg,1), N(leg,3), 'ro', 'MarkerFaceColor', 'r');
xlabel('x (mm, forward)'); ylabel('z (mm, up)'); title('FL workspace, side view (\theta_1 = 0)');
legend('reachable foot centre', 'hip-pitch axis', 'WALK foot', 'Location', 'southwest');
subplot(1, 2, 2); plot(wf(:,2), wf(:,3), '.', 'Color', [0.6 0.8 0.6]); hold on; axis equal; grid on;
plot(P.YA, P.ZA, 'k^', 'MarkerFaceColor', 'k'); plot(N(leg,2), N(leg,3), 'ro', 'MarkerFaceColor', 'r');
xlabel('y (mm, left)'); ylabel('z (mm, up)'); title('FL workspace, front view (\theta_1 -40 .. 30 deg)');
if SAVE, savefig(f1, 'one_leg_workspace'); end

% ---------------------------------------------------------------- 2. one cycle: targets, IK, FK check
dt = 0.01; t = 0:dt:g.T; nt = numel(t);
pf = zeros(nt, 3); q = zeros(nt, 3); sw = false(nt, 1); err = zeros(nt, 1); okl = true(nt, 1);
tau = zeros(nt, 3); fz = zeros(nt, 1);
for k = 1:nt
    [p4, s4] = dragondog_gait_feet(t(k), v, g, N);
    pf(k, :) = p4(leg, :); sw(k) = s4(leg);
    [q(k, :), okl(k)] = dragondog_ik(leg, pf(k, :), P);
    err(k) = norm(dragondog_fk(leg, q(k, :), P) - pf(k, :));
    f = dragondog_foot_forces(p4, s4, P.com, W);            % N on each stance foot
    fz(k) = f(leg);
    J = dragondog_jacobian(leg, q(k, :), P);
    tau(k, :) = (J' * [0; 0; -fz(k)])' / 1000;               % N m (foot pushes down on the ground)
end
qd = [zeros(1, 3); diff(q) / dt];
fprintf('one leg (FL), creep 30 mm/s, T = %.1f s:\n', g.T);
fprintf('  max FK(IK(p)) error %.2e mm, all samples inside joint limits: %d\n', max(err), all(okl));
fprintf('  joint range  theta1 %.1f..%.1f  theta2 %.1f..%.1f  theta3 %.1f..%.1f deg\n', ...
        min(q(:,1)), max(q(:,1)), min(q(:,2)), max(q(:,2)), min(q(:,3)), max(q(:,3)));
fprintf('  peak joint speed %.0f / %.0f / %.0f deg/s (MG996R no-load %d at 4.8 V)\n', max(abs(qd)), P.speed(1));
fprintf('  peak |torque| %.2f / %.2f / %.2f N m = %.0f / %.0f / %.0f %% of 6 V stall\n', max(abs(tau)), ...
        100 * max(abs(tau)) / P.stall(2));

f2 = figure('Position', [50 50 1100 500]);
subplot(1, 2, 1); hold on; axis equal; grid on;
idx = round(linspace(1, nt, 13));
for k = idx
    [~, T] = dragondog_fk(leg, q(k, :), P); pts = squeeze(T(1:3, 4, :))';
    c = [0.2 0.4 0.8]; if sw(k), c = [0.9 0.4 0.1]; end
    plot(pts(:,1), pts(:,3), '-o', 'Color', c, 'MarkerSize', 3);
end
plot(pf(:,1), pf(:,3), 'k-', 'LineWidth', 1.5);
xlabel('x (mm)'); ylabel('z (mm)'); title('FL leg over one creep cycle (blue stance, orange swing)');
subplot(1, 2, 2); hold on; grid on;
plot(t, pf(:,1) - N(leg,1), 'LineWidth', 1.5); plot(t, pf(:,2) - N(leg,2), 'LineWidth', 1.5);
plot(t, pf(:,3) - N(leg,3), 'LineWidth', 1.5);
xlabel('t (s)'); ylabel('foot - stance (mm)'); legend('x', 'y (incl. body sway)', 'z', 'Location', 'northeast');
title('Foot target relative to the WALK foot');
if SAVE, savefig(f2, 'one_leg_trajectory'); end

f3 = figure('Position', [50 50 1100 700]);
nm = {'\theta_1 abduction', '\theta_2 hip pitch', '\theta_3 knee'};
for j = 1:3
    subplot(3, 3, j); plot(t, q(:, j), 'LineWidth', 1.5); hold on; grid on;
    plot(t([1 end]), P.lim(j, 1) * [1 1], 'r--', t([1 end]), P.lim(j, 2) * [1 1], 'r--');
    title(nm{j}); ylabel('deg');
    subplot(3, 3, 3 + j); plot(t, qd(:, j), 'LineWidth', 1.5); hold on; grid on;
    plot(t([1 end]), P.speed(1) * [1 1], 'r--', t([1 end]), -P.speed(1) * [1 1], 'r--'); ylabel('deg/s');
    title('joint speed (red: MG996R 4.8 V)');
    subplot(3, 3, 6 + j); plot(t, tau(:, j), 'LineWidth', 1.5); hold on; grid on;
    plot(t([1 end]), 0.5 * P.stall(2) * [1 1], 'r--', t([1 end]), -0.5 * P.stall(2) * [1 1], 'r--');
    ylabel('N m'); xlabel('t (s)'); title('static torque (red: 50 % stall 6 V)');
end
if SAVE, savefig(f3, 'one_leg_joints'); end

% ---------------------------------------------------------------- 6. servo commands
s = zeros(nt, 3); cnt = zeros(nt, 3);
for k = 1:nt, s(k, :) = dragondog_servo(q(k, :), [1 1 1], [0 0 0], P); [~, cnt(k, :)] = dragondog_pwm(s(k, :), P); end
f4 = figure('Position', [50 50 1100 400]);
subplot(1, 2, 1); plot(t, s, 'LineWidth', 1.5); grid on; xlabel('t (s)'); ylabel('servo command (deg)');
legend('abduction', 'hip', 'knee (crank \psi = \theta_3 + \beta)', 'Location', 'northeast'); title('Servo commands, 90 = neutral');
subplot(1, 2, 2); plot(t, cnt, 'LineWidth', 1.5); grid on; xlabel('t (s)'); ylabel('PCA9685 counts (50 Hz)');
title('PWM output (PROV pulse range 500-2500 us)');
if SAVE, savefig(f4, 'one_leg_servo'); end
fprintf('  servo commands: %.1f..%.1f / %.1f..%.1f / %.1f..%.1f deg\n', min(s(:,1)), max(s(:,1)), ...
        min(s(:,2)), max(s(:,2)), min(s(:,3)), max(s(:,3)));
