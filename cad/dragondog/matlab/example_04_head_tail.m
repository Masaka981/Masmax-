%% EXAMPLE 4 - Head look-at and tail cable kinematics
%  Book: chapter 7 (head) and chapter 8 (tail).
%  Run:  >> example_04_head_tail

P = dragondog_params();

%% 1. Head: point the snout at a target, then check where the snout really points
target = [400 120 60];                                   % body frame (mm)
yaw    = atan2d(target(2), target(1) - P.neck_x);        % look-at IK (chapter 7)
r      = hypot(target(1) - P.neck_x, target(2)) - (P.pitch_x - P.neck_x);
pitch  = atan2d(target(3) - P.pitch_z, r);
yaw    = min(max(yaw,   P.head_lim(1, 1)), P.head_lim(1, 2));   % respect the CAD limits
pitch  = min(max(pitch, P.head_lim(2, 1)), P.head_lim(2, 2));
nose   = dragondog_head_fk(yaw, pitch, [95 0 -2.5], P);  % snout tip, head frame (95, 0, -2.5)
fprintf('head: look at [%g %g %g] -> yaw %.1f deg, pitch %.1f deg, SG90 [%.1f %.1f], nose at [%.1f %.1f %.1f]\n', ...
        target, yaw, pitch, 90 + yaw, 90 + pitch, nose);

%% 2. Tail: two servos wind cables on 12 mm drums; the tail curls tip first
s_ud = 90 + 40;  s_lr = 90 - 25;                         % servo commands (deg, 90 = straight)
d    = P.tail.drum_r * deg2rad([s_ud s_lr] - 90);        % cable travel (mm): d = R * delta_s
[pts, th, psi] = dragondog_tail(d(1), d(2), P);
fprintf('tail: servos [%g %g] -> cables [%.2f %.2f] mm -> bend direction %.0f deg\n', s_ud, s_lr, d, psi);
fprintf('      joint bends (deg): %s\n', sprintf('%.1f ', th));
fprintf('      tip at [%.1f %.1f %.1f] mm (straight: [%.1f 0 %.1f])\n', pts(end, :), ...
        -P.tail.x0 - P.tail.base_l - P.tail.l0 * sum(P.tail.q .^ (0:P.tail.n - 1)), P.tail.z);
