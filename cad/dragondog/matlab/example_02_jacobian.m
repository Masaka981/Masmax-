%% EXAMPLE 2 - Jacobian: joint speeds for a foot velocity, joint torques for a foot load
%  Book: chapter 4 (differential kinematics) and chapter 5 (statics).
%  Run:  >> example_02_jacobian

P   = dragondog_params();
leg = 1;                                        % FL
N   = dragondog_walk_feet(P);                  % WALK stance feet
q   = dragondog_ik(leg, N(leg, :), P);         % WALK stance joints (deg)
J   = dragondog_jacobian(leg, q, P);            % 3x3, mm/rad, body frame

%% 1. Velocity: the stance foot slides backward under the body at 30 mm/s
pdot  = [-30 0 0]';                             % mm/s, body frame
qdot  = rad2deg(J \ pdot);                      % joint speeds (deg/s): solve J qdot = pdot
qdot(abs(qdot) < 1e-9) = 0;                     % print rounding noise as 0
fprintf('foot velocity [%g %g %g] mm/s  ->  joint speeds [%.1f %.1f %.1f] deg/s\n', pdot, qdot);

%% 2. Singularity check: det J = -L2 L3 v sin(theta3)
v = P.L2 * cosd(q(2)) + P.L3 * cosd(q(2) + q(3));
fprintf('det J = %.0f mm^3, formula %.0f mm^3\n', abs(det(J)), abs(-P.L2 * P.L3 * v * sind(q(3))));

%% 3. Statics: half the robot weight on this foot (two-foot diagonal while a leg swings)
F   = [0 0 -P.mass * P.g / 2]';                 % force the foot pushes on the ground (N)
tau = J' * F / 1000;                            % N m  (J in mm/rad -> divide by 1000)
fprintf('foot load %.1f N  ->  joint torques [%.3f %.3f %.3f] N m = [%.0f %.0f %.0f] %% of 6 V stall\n', ...
        -F(3), tau, 100 * abs(tau) / P.stall(2));
