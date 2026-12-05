function p = dragondog_head_fk(yaw, pitch, q, P)
%DRAGONDOG_HEAD_FK Body-frame position of head-frame point q = [a b c] (mm; a forward, b left, c up
% from the pitch axis) for head angles yaw, pitch (deg). Same convention as kinematics.head_fk (Python).
%   p = Tx(neck_x) * Rz(yaw) * Tx(-neck_x) * ( [pitch_x 0 pitch_z]' + Ry(-pitch) * q' )
if nargin < 4, P = dragondog_params(); end
if nargin < 3 || isempty(q), q = [0 0 0]; end
cp = cosd(pitch); sp = sind(pitch); cy = cosd(yaw); sy = sind(yaw);
x = P.pitch_x + q(1)*cp - q(3)*sp;
z = P.pitch_z + q(1)*sp + q(3)*cp;
y = q(2);
dx = x - P.neck_x;
p = [P.neck_x + dx*cy - y*sy; dx*sy + y*cy; z];
end
