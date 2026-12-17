function [f, ok] = dragondog_foot_forces(pf, swing, com, W)
%DRAGONDOG_FOOT_FORCES Static vertical ground forces (N) on the stance feet for a robot of weight W (N) whose centre
%   of mass projects to COM = [x y] (body frame, mm). Feet pf (4x3), swing (1x4 logical).
%   Equilibrium: sum f_i = W,  sum f_i x_i = W x_c,  sum f_i y_i = W y_c.
%   3 feet: unique solution. 4 feet: statically indeterminate -> minimum-norm solution f = A'(AA')^-1 b
%   (a stiff, level robot; real loads depend on servo compliance). ok = false if any force < 0 (tips over).
st = find(~swing);
f = zeros(1, 4);
A = [ones(1, numel(st)); pf(st, 1)'; pf(st, 2)'];
b = [W; W * com(1); W * com(2)];
if numel(st) == 3
    fs = A \ b;
else
    fs = A' * ((A * A') \ b);
end
f(st) = fs';
ok = all(fs >= -1e-9);
end
