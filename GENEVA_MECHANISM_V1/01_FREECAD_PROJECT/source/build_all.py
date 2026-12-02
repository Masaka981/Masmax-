"""Regenerate the complete GENEVA_MECHANISM_V1 package from params.py.

    python3 build_all.py            # everything (~10 min, motion sweep dominates)
    python3 build_all.py --quick    # skip the 3-D motion interference sweep re-run
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def quiet_occ():
    """OpenCascade's STEP writer prints to the C stdout; send it to /dev/null."""
    sys.stdout.flush()
    saved = os.dup(1)
    dn = os.open(os.devnull, os.O_WRONLY)
    os.dup2(dn, 1)
    return saved


def restore(saved):
    sys.stdout.flush()
    os.dup2(saved, 1)


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def main():
    t0 = time.time()
    import json
    import build_cad, validate, images, drawings, docs
    log("[1/5] CAD parts, assembly, STEP/STL/3MF/DXF/FCStd ...")
    s = quiet_occ()
    try:
        rep = build_cad.build(log=log)
    finally:
        restore(s)
    with open(os.path.join(build_cad.ROOT, "14_VALIDATION_REPORT", "cad_build_log.json"), "w") as f:
        json.dump(rep, f, indent=1, default=str)
    log(f"      {len(rep['files'])} files written and verified")
    if "--quick" not in sys.argv:
        log("[2/5] validation (geometry, kinematics, 2-D sweep, locking, 3-D interference) ...")
        validate.run()
    log("[3/5] rendered images ...")
    images.build(log=log)
    log("[4/5] technical and assembly drawings ...")
    drawings.build_part_drawings(log=lambda *a: None)
    imgs = {"exploded_labeled": os.path.join(images.IMG, "exploded_labeled.png"),
            "assembly_labeled": os.path.join(images.IMG, "assembly_labeled.png"),
            "motion_sequence": os.path.join(drawings.ROOT, "14_VALIDATION_REPORT", "figures", "motion_sequence.png"),
            "mechanism_iso": os.path.join(images.IMG, "mechanism_iso.png")}
    drawings.build_assembly_drawings(imgs, log=log)
    log("[5/5] documents and BOM ...")
    docs.build_all_docs(log=log)
    log(f"done in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
