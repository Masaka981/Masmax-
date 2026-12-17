function [us, counts] = dragondog_pwm(s, P)
%DRAGONDOG_PWM Servo command angle s (deg, 0..180) -> pulse width (us) and PCA9685 counts at 50 Hz (4096 per 20 ms).
%   us = pulse0 + s/180 * (pulse180 - pulse0). PROV pulse range: measure each servo (P.pulse).
if nargin < 2, P = dragondog_params(); end
s = min(max(s, 0), 180);
us = P.pulse(1) + s / 180 * (P.pulse(2) - P.pulse(1));
counts = round(us * 4096 / 20000);
end
