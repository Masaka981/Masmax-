%% EXAMPLE 3 - The firmware control tick, written out in MATLAB
%  Book: chapter 9 (gaits) and chapter 11 (firmware). Same order of operations as loop() in DragonDog.ino.
%  Run:  >> example_03_control_tick

P    = dragondog_params();
g    = P.creep;                     % creep gait: T, s, h, sway, lift phases
N    = dragondog_walk_feet(P);      % nominal feet
v    = [30 0 0];                    % body twist: 30 mm/s forward, no turn
dt   = 0.020;                       % 50 Hz tick = PCA9685 frame
legs = {'FL', 'FR', 'RL', 'RR'};

fprintf('  t (s) | legs in the air | FL theta (deg)          | FL counts\n');
for t = 0 : 10 * dt : g.T                               % print every 10th tick of one cycle
    [pf, swing] = dragondog_gait_feet(t, v, g, N);      % 1. gait  -> 4 foot targets
    q  = dragondog_ik(1, pf(1, :), P);                  % 2. IK    -> FL joint angles
    s  = dragondog_servo(q, [1 1 1], [0 0 0], P);       % 3. servo -> command angles
    [~, n] = dragondog_pwm(s, P);                       % 4. PWM   -> PCA9685 counts
    up = strjoin(legs(swing), ' ');
    if isempty(up), up = '-'; end
    fprintf('  %5.2f | %-15s | %6.2f %6.2f %7.2f | %d %d %d\n', t, up, q, n);
end
