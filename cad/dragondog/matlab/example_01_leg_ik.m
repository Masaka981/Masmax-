%% EXAMPLE 1 - Inverse kinematics of all four legs, checked by forward kinematics
%  Book: chapter 3 (inverse kinematics) and chapter 10 (servo mapping).
%  Run:  >> example_01_leg_ik
%
%  Goal: put every foot on its WALK stance point, find the joint angles, prove them with FK,
%        then turn them into servo angles and PCA9685 counts.

P    = dragondog_params();          % geometry, limits, gait and servo parameters
legs = {'FL', 'FR', 'RL', 'RR'};
N    = dragondog_walk_feet(P);      % 4x3 target feet, body frame (mm)

fprintf('%-3s | %-22s | %-24s | %-9s | %s\n', 'leg', 'target p (mm)', 'theta (deg)', 'FK error', 'PCA9685 counts');
for leg = 1:4
    p       = N(leg, :);                                    % 1. the target
    [q, ok] = dragondog_ik(leg, p, P);                      % 2. inverse kinematics
    err     = norm(dragondog_fk(leg, q, P) - p);            % 3. prove it: FK(IK(p)) = p
    dirs    = [1 1 1] * P.sign(leg, 2);                     % 4. PROV calibration: right legs mirrored
    s       = dragondog_servo(q, dirs, [0 0 0], P);         %    servo angles (deg)
    [~, n]  = dragondog_pwm(s, P);                          % 5. pulse -> PCA9685 counts
    fprintf('%-3s | %6.1f %6.1f %7.1f | %6.2f %6.2f %7.2f %s | %8.1e | %d %d %d\n', ...
            legs{leg}, p, q, char('!' * ~ok + ' ' * ok), err, n);
end
