#!/usr/bin/python3
"""Dump footprint placement data (for render3d.py, which needs matplotlib)."""
import json
import sys

import pcbnew as P

OX, OY = 100.0, 50.0
b = P.LoadBoard(sys.argv[1])
parts = []
for fp in b.GetFootprints():
    bb = None
    for g in fp.GraphicalItems():
        if g.GetLayer() == P.F_CrtYd:
            gb = g.GetBoundingBox()
            if bb is None:
                bb = gb
            else:
                bb.Merge(gb)
    if bb is None:
        bb = fp.GetBoundingBox(False, False)
    pads = []
    for pd in fp.Pads():
        pos = pd.GetPosition()
        pads.append([P.ToMM(pos.x) - OX, P.ToMM(pos.y) - OY])
    parts.append(dict(
        ref=fp.GetReference(), value=fp.GetValue(),
        fpid=fp.GetFPIDAsString(),
        x=P.ToMM(fp.GetPosition().x) - OX, y=P.ToMM(fp.GetPosition().y) - OY,
        rot=fp.GetOrientationDegrees(),
        bbox=[P.ToMM(bb.GetX()) - OX, P.ToMM(bb.GetY()) - OY,
              P.ToMM(bb.GetRight()) - OX, P.ToMM(bb.GetBottom()) - OY],
        pads=pads))
json.dump(parts, open(sys.argv[2], "w"), indent=1)
