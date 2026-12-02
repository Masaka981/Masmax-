"""
MASMAX six-axis servo controller -- single source of truth.

Every part, its footprint, its value, its ordering data and the net on
every pin is defined here once.  build_sch.py (schematic), build_pcb.py
(PCB) and make_outputs.py (BOM, verification) all import this file, and
verify_netlist.py checks that the schematic netlist exported by KiCad and
the copper on the PCB agree pin-for-pin.

Status of each data item is tracked in the `verify` field:
  "lib"    - symbol/footprint taken unchanged from the official KiCad 7
             libraries (reviewed by the KiCad library team).
  "custom" - drawn for this project from the manufacturer datasheet;
             MUST be checked against the current datasheet before ordering.
  "check"  - an electrical rating that must be confirmed on the
             manufacturer datasheet / distributor page before ordering.
"""

PROJECT = "masmax_servo_controller"
TITLE = "MASMAX Six-Axis Servo Controller"
REV = "A"
DATE = "2026-12-02"

# ---------------------------------------------------------------- nets
# Power nets
NET_VIN = "VIN_RAW"        # XT60 (+) to fuse, UNFUSED
NET_6V = "+6V"             # fused servo rail
NET_6VL = "+6V_LOGIC"      # after isolation diode, LDO input / hold-up
NET_5V = "+5V"             # LT1763-5 output, Nano 5V pin + HC-05 VCC
NET_GND = "GND"

SERVOS = [
    # (Nano pin number, Arduino pin, joint name, short silk name)
    (5, "D2", "BASE", "BASE"),
    (6, "D3", "SHOULDER", "SHLDR"),
    (7, "D4", "ELBOW", "ELBOW"),
    (8, "D5", "WRIST_PITCH", "W-PITCH"),
    (9, "D6", "WRIST_ROT", "W-ROT"),
    (10, "D7", "GRIPPER", "GRIP"),
]


def pwm_net(i):
    return "PWM_%s" % SERVOS[i][2]          # Nano pin side of series R


def sig_net(i):
    return "SERVO_%s" % SERVOS[i][2]        # connector side of series R


# ---------------------------------------------------------- components
# pins: {pad number: net name or None (no connect)}
PARTS = []


def part(ref, value, symbol, footprint, pins, **kw):
    d = dict(ref=ref, value=value, symbol=symbol, footprint=footprint,
             pins=pins)
    d.update(kw)
    PARTS.append(d)
    return d


# ---- Power entry --------------------------------------------------------
part("J1", "XT60PW-M", "Connector_Generic:Conn_01x02",
     "Connector_AMASS:AMASS_XT60PW-M_1x02_P7.20mm_Horizontal",
     {"1": NET_GND, "2": NET_VIN},
     mfr="Amass", mpn="XT60PW-M",
     desc="6V DC input, XT60 PCB right-angle male, keyed (polarised)",
     rating="Manufacturer rating 30A continuous (check)", verify="check",
     note="Pad 1 = - (GND), pad 2 = + per the KiCad footprint silk.  Confirm the +/- moulding on the housing "
          "matches the silkscreen before soldering.")

part("F1", "ATO 20A", "Device:Fuse",
     "Fuse:FuseHolder_Blade_ATO_Littelfuse_FLR_178.6165",
     {"1": NET_VIN, "2": NET_6V},
     mfr="Littelfuse", mpn="178.6165.0002 holder + ATO 20A 32V fuse",
     desc="PCB blade-fuse holder (FLR) with 20A ATO/ATC fuse",
     rating="Fuse 20A/32V; holder current rating must be >= 20A (check)",
     verify="check")

part("D1", "SMBJ6.5A", "Diode:SMAJ6.5A", "Diode_SMD:D_SMB",
     {"1": NET_6V, "2": NET_GND},
     mfr="Littelfuse", mpn="SMBJ6.5A",
     desc="600W unidirectional TVS, VRWM 6.5V, on fused +6V rail",
     rating="VRWM 6.5V, 600W 10/1000us (check)", verify="check",
     symbol_note="KiCad SMAJ6.5A symbol (same pinout: 1=K, 2=A) "
                 "used with the SMB footprint")

part("C1", "1000uF 16V", "Device:C_Polarized",
     "Capacitor_THT:CP_Radial_D10.0mm_P5.00mm",
     {"1": NET_6V, "2": NET_GND},
     mfr="Panasonic", mpn="EEU-FR1C102 (or equiv. low-ESR 10mm)",
     desc="Bulk servo reservoir at input", rating="16V, low ESR (check ripple)",
     verify="check")
part("C2", "1000uF 16V", "Device:C_Polarized",
     "Capacitor_THT:CP_Radial_D10.0mm_P5.00mm",
     {"1": NET_6V, "2": NET_GND},
     mfr="Panasonic", mpn="EEU-FR1C102 (or equiv. low-ESR 10mm)",
     desc="Bulk servo reservoir at input", rating="16V, low ESR (check ripple)",
     verify="check")
part("C3", "470uF 16V", "Device:C_Polarized",
     "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm",
     {"1": NET_6V, "2": NET_GND},
     mfr="Panasonic", mpn="EEU-FR1C471 (or equiv. low-ESR 8mm)",
     desc="Bulk servo reservoir at far end of servo bus",
     rating="16V, low ESR (check ripple)", verify="check")
part("C4", "470uF 16V", "Device:C_Polarized",
     "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm",
     {"1": NET_6V, "2": NET_GND},
     mfr="Panasonic", mpn="EEU-FR1C471 (or equiv. low-ESR 8mm)",
     desc="Bulk servo reservoir at far end of servo bus",
     rating="16V, low ESR (check ripple)", verify="check")

# ---- Servo outputs --------------------------------------------------------
for i, (npin, apin, joint, short) in enumerate(SERVOS):
    part("J%d" % (i + 2), "SERVO_%s" % joint, "Connector_Generic:Conn_01x03",
         "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
         {"1": sig_net(i), "2": NET_6V, "3": NET_GND},
         mfr="any", mpn="1x3 2.54mm male header, gold, >=3A/contact",
         desc="MG996R connector %s (%s): 1=signal(orange) 2=+6V(red) "
              "3=GND(brown)" % (joint, apin),
         rating="contact rating >= 3A (check header datasheet)",
         verify="check")
    part("R%d" % (i + 1), "330", "Device:R", "Resistor_SMD:R_0805_2012Metric",
         {"1": pwm_net(i), "2": sig_net(i)},
         mfr="any", mpn="0805 330R 1% 0.125W",
         desc="Series resistor, servo signal %s" % joint, verify="lib")

# ---- Arduino Nano -----------------------------------------------------------
nano_pins = {str(n): None for n in range(1, 31)}
nano_pins.update({"4": NET_GND, "29": NET_GND, "27": NET_5V,
                  "13": "BT_TXD", "14": "NANO_D11_TX"})
for i, s in enumerate(SERVOS):
    nano_pins[str(s[0])] = pwm_net(i)
part("A1", "Arduino_Nano_v3.x", "MCU_Module:Arduino_Nano_v3.x",
     "Module:Arduino_Nano", nano_pins,
     mfr="Arduino", mpn="A000005 (Nano classic, ATmega328P) + 2x 1x15 "
                        "2.54mm female header",
     desc="Controller, plugged into two 1x15 sockets; powered on its 5V pin",
     verify="lib",
     note="VIN (pin 30) deliberately NOT connected: 5V is supplied by U1 "
          "directly to the 5V pin, and servo power never passes through "
          "the Nano.")

# ---- 5V logic supply --------------------------------------------------------
part("D2", "SS34", "Diode:SS34", "Diode_SMD:D_SMA",
     {"1": NET_6VL, "2": NET_6V},
     mfr="Vishay / onsemi", mpn="SS34",
     desc="Isolation diode: servo dips cannot pull down the LDO input",
     rating="40V 3A Schottky (check Vf at 0.1A)", verify="lib")
part("C5", "1000uF 16V", "Device:C_Polarized",
     "Capacitor_THT:CP_Radial_D10.0mm_P5.00mm",
     {"1": NET_6VL, "2": NET_GND},
     mfr="Panasonic", mpn="EEU-FR1C102 (or equiv.)",
     desc="Logic hold-up reservoir behind D2", verify="check")
part("C6", "10uF 25V X7R", "Device:C", "Capacitor_SMD:C_1206_3216Metric",
     {"1": NET_6VL, "2": NET_GND},
     mfr="Murata", mpn="GRM31CR71E106KA12 (or equiv.)",
     desc="LT1763 input capacitor", verify="check")
part("U1", "LT1763-5", "masmax:LT1763-5_S8",
     "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
     {"1": NET_5V, "2": NET_5V, "3": NET_GND, "4": "LDO_BYP",
      "5": NET_6VL, "6": NET_GND, "7": NET_GND, "8": NET_6VL},
     mfr="Analog Devices", mpn="LT1763CS8-5#PBF",
     desc="500mA low-noise LDO, fixed 5V, SO-8",
     verify="custom",
     note="S8 pinout used: 1 OUT, 2 SENSE, 3 GND, 4 BYP, 5 SHDN, 6 GND, "
          "7 GND, 8 IN.  Confirm against the 'Pin Functions' section of "
          "the current ADI LT1763 datasheet before ordering.")
part("C7", "10uF 25V X7R", "Device:C", "Capacitor_SMD:C_1206_3216Metric",
     {"1": NET_5V, "2": NET_GND},
     mfr="Murata", mpn="GRM31CR71E106KA12 (or equiv.)",
     desc="LT1763 output capacitor (stability)", verify="check")
part("C8", "10nF 50V X7R", "Device:C", "Capacitor_SMD:C_0805_2012Metric",
     {"1": "LDO_BYP", "2": NET_5V},
     mfr="any", mpn="0805 10nF 50V X7R",
     desc="LT1763 BYP-to-OUT noise bypass capacitor", verify="check")

# ---- Indicators -------------------------------------------------------------
part("R7", "1k5", "Device:R", "Resistor_SMD:R_0805_2012Metric",
     {"1": NET_6V, "2": "LED6_A"}, mfr="any", mpn="0805 1k5 1%",
     desc="+6V LED resistor", verify="lib")
part("D3", "RED", "Device:LED", "LED_SMD:LED_0805_2012Metric",
     {"1": NET_GND, "2": "LED6_A"}, mfr="any", mpn="0805 red LED",
     desc="+6V servo rail present", verify="lib")
part("R8", "1k", "Device:R", "Resistor_SMD:R_0805_2012Metric",
     {"1": NET_5V, "2": "LED5_A"}, mfr="any", mpn="0805 1k 1%",
     desc="+5V LED resistor", verify="lib")
part("D4", "GREEN", "Device:LED", "LED_SMD:LED_0805_2012Metric",
     {"1": NET_GND, "2": "LED5_A"}, mfr="any", mpn="0805 green LED",
     desc="+5V logic rail present", verify="lib")

# ---- Bluetooth --------------------------------------------------------------
part("J8", "HC-05", "Connector_Generic:Conn_01x06",
     "Connector_PinSocket_2.54mm:PinSocket_1x06_P2.54mm_Vertical",
     {"1": None, "2": NET_5V, "3": NET_GND, "4": "BT_TXD",
      "5": "BT_RXD", "6": None},
     mfr="any", mpn="1x6 2.54mm female header",
     desc="HC-05 breakout (ZS-040 style): 1 EN/KEY, 2 VCC, 3 GND, 4 TXD, "
          "5 RXD, 6 STATE",
     verify="check",
     note="HC-05 breakouts differ.  Check the pin names printed on YOUR "
          "module against the silkscreen before plugging it in.")
part("R9", "1k", "Device:R", "Resistor_SMD:R_0805_2012Metric",
     {"1": "BT_RXD", "2": "NANO_D11_TX"}, mfr="any", mpn="0805 1k 1%",
     desc="Divider top: Nano TX (5V) to HC-05 RXD", verify="lib")
part("R10", "2k", "Device:R", "Resistor_SMD:R_0805_2012Metric",
     {"1": "BT_RXD", "2": NET_GND}, mfr="any", mpn="0805 2k 1%",
     desc="Divider bottom: 5V x 2k/3k = 3.33V at HC-05 RXD", verify="lib")

# ---- Test points & mechanics -------------------------------------------------
part("TP1", "+6V", "Connector:TestPoint",
     "TestPoint:TestPoint_THTPad_D2.0mm_Drill1.0mm", {"1": NET_6V},
     mfr="-", mpn="-", desc="Test point +6V", verify="lib", bom=False)
part("TP2", "+5V", "Connector:TestPoint",
     "TestPoint:TestPoint_THTPad_D2.0mm_Drill1.0mm", {"1": NET_5V},
     mfr="-", mpn="-", desc="Test point +5V", verify="lib", bom=False)
part("TP3", "GND", "Connector:TestPoint",
     "TestPoint:TestPoint_THTPad_D2.0mm_Drill1.0mm", {"1": NET_GND},
     mfr="-", mpn="-", desc="Test point GND", verify="lib", bom=False)
for n in range(1, 5):
    part("H%d" % n, "M3", "Mechanical:MountingHole",
         "MountingHole:MountingHole_3.2mm_M3", {},
         mfr="-", mpn="-", desc="M3 mounting hole, isolated", verify="lib",
         bom=False)


def by_ref(ref):
    for p in PARTS:
        if p["ref"] == ref:
            return p
    raise KeyError(ref)


def all_nets():
    s = set()
    for p in PARTS:
        for n in p["pins"].values():
            if n:
                s.add(n)
    return sorted(s)
