function N = dragondog_walk_feet(P)
%DRAGONDOG_WALK_FEET Nominal (mid-stance) feet of the WALK stance, 4x3 body frame (rows FL FR RL RR).
%   Foot centre P.walk(1) mm outboard of the abduction axis and P.walk(2) mm below the hip axis, under the hip-pitch
%   axis. Chosen in gait.py: lowest peak servo torque in the creep with every motion case reachable.
if nargin < 1, P = dragondog_params(); end
N = zeros(4, 3);
for leg = 1:4
    s = P.sign(leg, :);
    N(leg, :) = [s(1) * P.XH, s(2) * (P.YA + P.walk(1)), P.ZA - P.walk(2)];
end
end
