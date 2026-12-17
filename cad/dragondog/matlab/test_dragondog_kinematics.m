% TEST_DRAGONDOG_KINEMATICS  FK/IK round trip for all four legs inside the joint limits.
P = dragondog_params();
rng(1); worst = 0; n = 0;
for i = 1:5000
    q = P.lim(:, 1)' + rand(1, 3) .* (P.lim(:, 2) - P.lim(:, 1))';
    if P.L2*cosd(q(2)) + P.L3*cosd(q(2)+q(3)) <= 1, continue; end   % foot above hip: not the walking branch
    for leg = 1:4
        p = dragondog_fk(leg, q, P);
        q2 = dragondog_ik(leg, p, P);
        worst = max(worst, max(abs(q2 - q))); n = n + 1;
    end
end
fprintf('FK->IK round trip, %d samples: max error %.2e deg\n', n, worst);
assert(worst < 1e-6);
p = dragondog_fk(1, P.home, P);
fprintf('FL foot at HOME: [%.1f %.1f %.1f] mm (CAD: 135.2 119.4 -98.7)\n', p);
tip = dragondog_head_fk(0, 0, [95 0 -2.5], P);
fprintf('Head nose tip at yaw = pitch = 0: [%.1f %.1f %.1f] mm (Python: 259.0 0.0 133.5)\n', tip);
t2 = dragondog_head_fk(20, -10, [95 0 -2.5], P);
fprintf('Head nose tip at yaw 20, pitch -10: [%.2f %.2f %.2f] mm (Python: 250.66 36.64 117.04)\n', t2);
[pts, th] = dragondog_tail(0, 0, P);
fprintf('Tail straight: joint 0 [%.1f %.1f %.1f], tip [%.2f %.2f %.2f] mm (Python: -156 0 46 / -325.68 0 46)\n', pts(1,:), pts(end,:));
full = sum(P.tail.rc * P.tail.d0 * P.tail.q.^(0:P.tail.n-1)) * deg2rad(P.tail.stop);
[pts, th] = dragondog_tail(0.55 * full, -0.35 * full, P);
fprintf('Tail up 55%% + right 35%%: tip [%.2f %.2f %.2f] mm (Python: -262.60 -48.66 122.46), full curl %.2f mm cable (18.48)\n', pts(end,:), full);

% ---- stage 9 additions: Jacobian, gait vs the Python reference, foot forces, servo / PWM mapping
J = dragondog_jacobian(2, [-20 35 -70], P); Jn = zeros(3); h = 1e-6;
for j = 1:3
    dq = zeros(1, 3); dq(j) = h * 180 / pi;
    Jn(:, j) = (dragondog_fk(2, [-20 35 -70] + dq, P) - dragondog_fk(2, [-20 35 -70] - dq, P))' / (2 * h);
end
fprintf('Analytic vs numerical Jacobian (FR): max difference %.2e mm/rad\n', max(abs(J(:) - Jn(:))));
assert(max(abs(J(:) - Jn(:))) < 1e-4);
R = csvread('ref_gait.csv');
cases = [30 0 0; -30 0 0; 0 10 0; 0 -10 0; 0 0 5; 20 0 4; 0 0 0];
N = dragondog_walk_feet(P); ep = 0; eq = 0; em = 0;
for r = 1:size(R, 1)
    [pf, sw] = dragondog_gait_feet(R(r, 2), R(r, 3:5), P.creep, N);
    for leg = 1:4
        c = 5 + (leg - 1) * 6;
        ep = max(ep, max(abs(pf(leg, :) - R(r, c+1:c+3))));
        eq = max(eq, max(abs(dragondog_ik(leg, pf(leg, :), P) - R(r, c+4:c+6))));
    end
    em = max(em, abs(dragondog_support_margin(pf, sw, P.com) - R(r, end)));
end
fprintf('Gait vs Python (gait.py, %d samples, 7 cases): feet %.1e mm, joints %.1e deg, margin %.1e mm\n', ...
        size(R, 1), ep, eq, em);
assert(ep < 1e-6 && eq < 1e-6 && em < 1e-6);
[pf, sw] = dragondog_gait_feet(0.25, [30 0 0], P.creep, N);
f = dragondog_foot_forces(pf, sw, P.com, P.mass * P.g);
fprintf('Foot forces at t = 0.25 s (RL up): [%.2f %.2f %.2f %.2f] N, sum %.2f N = W\n', f, sum(f));
assert(abs(sum(f) - P.mass * P.g) < 1e-9 && abs(f * pf(:, 1)) < 1e-9 && abs(f * pf(:, 2)) < 1e-9);
s = dragondog_servo(P.home, [1 1 1], [0 0 0], P); [us, cnt] = dragondog_pwm(s, P);
fprintf('HOME -> servo [%.1f %.1f %.1f] deg -> [%.0f %.0f %.0f] us -> PCA9685 [%d %d %d]\n', s, us, cnt);
qw = dragondog_ik(1, N(1, :), P);
fprintf('WALK stance joints (FL): [%.2f %.2f %.2f] deg (Python -26.21 34.05 -65.72)\n', qw);
disp('all tests passed');
