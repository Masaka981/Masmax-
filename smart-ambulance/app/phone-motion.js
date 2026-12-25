// Tilt and vibration from a phone's accelerometer, in the firmware's sign convention
// (+roll = left side up, +pitch = nose down). Phone flat, screen up, top edge forward.
export class MotionMeter {
  slow = null; meanSq = 0;
  /** Device axes in m/s^2, gravity included. Platforms disagree on the sign, so z decides it. */
  add(dx, dy, dz, dt) {
    const sign = (this.slow ? this.sign : (this.sign = dz < 0 ? -1 : 1));
    const a = [sign * dy, -sign * dx, sign * dz];            // forward, left, up
    if (!this.slow) { this.slow = a; return; }
    const k = dt / (0.16 + dt); let sum = 0;
    a.forEach((v, i) => { this.slow[i] += k * (v - this.slow[i]); sum += (v - this.slow[i]) ** 2; });
    this.meanSq += dt / (0.5 + dt) * (sum - this.meanSq);
  }
  read() {
    if (!this.slow) return null;
    const [x, y, z] = this.slow, deg = 180 / Math.PI;
    return { roll: Math.atan2(y, z) * deg, pitch: Math.atan2(-x, Math.hypot(y, z)) * deg, vib: Math.sqrt(this.meanSq) };
  }
}
