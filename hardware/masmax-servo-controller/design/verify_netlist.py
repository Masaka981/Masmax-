#!/usr/bin/python3
"""
Three-way connectivity check:  design.py  <->  schematic  <->  PCB.

  1. exports the schematic netlist with kicad-cli,
  2. reads the pad nets from the routed .kicad_pcb with pcbnew,
  3. compares every (reference, pin) -> net assignment.

Also checks, on the PCB, that every pad of a net is copper-connected
(pcbnew connectivity, zones filled) - i.e. zero unrouted connections.
Exit status 0 only if everything matches.
"""
import os
import subprocess
import sys
import tempfile

import pcbnew as P

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design as D  # noqa: E402
from sexpr import parse, find, uq  # noqa: E402

KDIR = os.path.join(HERE, "..", "kicad")
SCH = os.path.join(KDIR, D.PROJECT + ".kicad_sch")
PCB = os.path.join(KDIR, D.PROJECT + ".kicad_pcb")


def sch_netlist():
    out = os.path.join(tempfile.mkdtemp(), "n.net")
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "-o", out, SCH],
                   check=True, capture_output=True)
    tree = parse(open(out).read())
    nets = find(tree, "nets")[0]
    res = {}
    for n in find(nets, "net"):
        name = uq(find(n, "name")[0][1]).lstrip("/")
        for node in find(n, "node"):
            ref = uq(find(node, "ref")[0][1])
            pin = uq(find(node, "pin")[0][1])
            res[(ref, pin)] = name
    comps = {uq(find(c, "ref")[0][1]) for c in find(find(tree, "components")[0], "comp")}
    return res, comps


def norm(net):
    return None if (net is None or net.startswith("unconnected-")
                    or net.startswith("Net-(")) else net


def main():
    errors = []
    sch, sch_comps = sch_netlist()
    board = P.LoadBoard(PCB)
    P.ZONE_FILLER(board).Fill(board.Zones())
    pcb = {}
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNumber():
                n = pad.GetNetname()
                key = (fp.GetReference(), pad.GetNumber())
                if pcb.get(key) and pcb[key] != n:
                    errors.append("PCB pad %s has two nets" % (key,))
                pcb[key] = n or None

    want = {}
    for p in D.PARTS:
        for pin, net in p["pins"].items():
            want[(p["ref"], pin)] = net
        if p["pins"] and p["ref"] not in sch_comps:
            errors.append("%s missing from schematic" % p["ref"])

    checked = 0
    for key, net in sorted(want.items()):
        s = norm(sch.get(key))
        b = norm(pcb.get(key))
        checked += 1
        if s != net:
            errors.append("SCH %s.%s: %s (design says %s)" % (key + (s, net)))
        if b != net:
            errors.append("PCB %s.%s: %s (design says %s)" % (key + (b, net)))
    for key in pcb:
        if key not in want and key[0] in {p["ref"] for p in D.PARTS} \
                and pcb[key]:
            errors.append("PCB pad %s.%s on net %s not in design" %
                          (key + (pcb[key],)))

    # power-architecture rules
    for (ref, pin), net in sorted(pcb.items()):
        if ref == "A1" and net in (D.NET_6V, D.NET_6VL, D.NET_VIN):
            errors.append("Nano pin %s is on servo power net %s" % (pin, net))
    if pcb.get(("A1", "30")):
        errors.append("Nano VIN (pin 30) must stay unconnected")
    for i in range(6):
        if pcb.get(("J%d" % (i + 2), "2")) != D.NET_6V:
            errors.append("servo J%d power pin not on +6V" % (i + 2))
    print("power rules: Nano isolated from +6V/VIN_RAW, VIN unused, "
          "all six servo connectors on the fused +6V rail")

    conn = board.GetConnectivity()
    conn.RecalculateRatsnest()
    unrouted = conn.GetUnconnectedCount(False)
    if unrouted:
        errors.append("PCB has %d unrouted connections" % unrouted)

    print("pins checked: %d   schematic nets: %d   PCB unrouted: %d" %
          (checked, len({v for v in sch.values() if norm(v)}), unrouted))
    for e in errors:
        print("ERROR:", e)
    print("RESULT:", "PASS" if not errors else "FAIL (%d)" % len(errors))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
