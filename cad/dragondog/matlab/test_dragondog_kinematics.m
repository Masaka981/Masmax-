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
fprintf('FL foot at HOME: [%.1f %.1f %.1f] mm (CAD: 169.7 89.4 -98.0)\n', p);
