// An emulated Arduino Uno (avr8js) with serial, servo pulses and fake MPU-6050 sensors on I2C.
import { readFileSync } from 'node:fs';
import { CPU, AVRTimer, timer0Config, timer1Config, timer2Config, AVRUSART, usart0Config, AVRTWI, twiConfig,
  AVRIOPort, portBConfig, portCConfig, portDConfig, avrInstruction, AVREEPROM, EEPROMMemoryBackend } from 'avr8js';

const HZ = 16e6;
export class Uno {
  constructor(hexFile, sensors = {}) {
    const flash = new Uint8Array(0x8000);
    for (const l of readFileSync(hexFile, 'utf8').split('\n')) {
      if (l[0] !== ':' || l.slice(7, 9) !== '00') continue;
      const n = parseInt(l.slice(1, 3), 16), a = parseInt(l.slice(3, 7), 16);
      for (let i = 0; i < n; i++) flash[a + i] = parseInt(l.slice(9 + i * 2, 11 + i * 2), 16);
    }
    this.cpu = new CPU(new Uint16Array(flash.buffer));
    this.parts = [timer0Config, timer1Config, timer2Config].map((c) => new AVRTimer(this.cpu, c));
    new AVREEPROM(this.cpu, new EEPROMMemoryBackend(1024));
    this.B = new AVRIOPort(this.cpu, portBConfig); this.C = new AVRIOPort(this.cpu, portCConfig); this.D = new AVRIOPort(this.cpu, portDConfig);
    this.D.setPin(2, true); this.D.setPin(7, true);           // pull-ups
    this.uart = new AVRUSART(this.cpu, usart0Config, HZ);
    this.lines = []; let text = '';
    this.uart.onByteTransmit = (b) => { if (b === 10) { this.lines.push(text.trim()); text = ''; } else text += String.fromCharCode(b); };
    this.rx = [];
    // Servo pulse widths on D9 / D10 / D11
    this.pulse = {}; let was = 0, rise = {};
    this.B.addListener((v) => { for (const bit of [1, 2, 3]) { const m = 1 << bit;
      if ((v & m) && !(was & m)) rise[bit] = this.cpu.cycles;
      if (!(v & m) && (was & m)) this.pulse[bit + 8] = (this.cpu.cycles - rise[bit]) / 16; } was = v; });
    // I2C sensors
    const twi = new AVRTWI(this.cpu, twiConfig, HZ); let dev = null, reg = 0, first = false, data = [];
    twi.eventHandler = {
      start: () => twi.completeStart(), stop: () => { dev = null; twi.completeStop(); },
      connectToSlave: (addr, write) => { dev = sensors[addr]; first = write; if (dev && !write && reg === 0x3B) data = mpuBytes(dev(this.ms)); twi.completeConnect(!!dev); },
      writeByte: (v) => { if (first) { reg = v; first = false; } twi.completeWrite(true); },
      readByte: () => twi.completeRead(data.shift() ?? 0),
    };
  }
  get ms() { return this.cpu.cycles / 16000; }
  send(line) { this.rx.push(...Buffer.from(`${line}\n`)); }
  run(ms, each) {
    const end = this.cpu.cycles + ms * 16000; let nextRx = 0, n = 0;
    while (this.cpu.cycles < end) {
      avrInstruction(this.cpu); this.cpu.tick();
      if (this.rx.length && this.cpu.cycles >= nextRx) { if (this.uart.writeByte(this.rx[0])) this.rx.shift(); nextRx = this.cpu.cycles + 1500; }
      if (each && (++n & 1023) === 0) each();
    }
  }
}
// A fake sensor returns { roll, pitch, rate }, or the 14 raw bytes itself.
function mpuBytes(v) {
  if (Array.isArray(v)) return v;
  const { roll = 0, pitch = 0, rate = 0 } = v;
  const r = roll * Math.PI / 180, p = pitch * Math.PI / 180, out = [];
  for (const v of [-Math.sin(p) * 8192, Math.cos(p) * Math.sin(r) * 8192, Math.cos(p) * Math.cos(r) * 8192, 0, rate * 65.5, 0, 0]) {
    const i = Math.round(v) & 0xffff; out.push(i >> 8, i & 255);
  }
  return out;
}
