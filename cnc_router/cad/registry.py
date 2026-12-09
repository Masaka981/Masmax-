"""Loads every part file in parts/ and caches the solids."""
import glob, importlib.util, os
HERE = os.path.dirname(os.path.abspath(__file__))
_mods, _shapes = {}, {}
def modules():
    if not _mods:
        for f in sorted(glob.glob(os.path.join(HERE, "parts", "*.py"))):
            name = os.path.basename(f)[:-3]
            sp = importlib.util.spec_from_file_location(name.replace("-", "_"), f)
            m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
            _mods[m.PART["pn"]] = m
    return _mods
def part(pn): return modules()[pn]
def shape(pn):
    if pn not in _shapes:
        _shapes[pn] = modules()[pn].make().val()
    return _shapes[pn]
