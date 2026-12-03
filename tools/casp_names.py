"""Resolve CAS part ids (CASP instance ids) to names.
   py -3.12 tools/casp_names.py <id> [<id> ...]   (decimal or 0x hex; scans the installed game)"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from dbpf import Package

GAME = Path("C:/Games/The Sims 4")
wanted = {int(a, 0) for a in sys.argv[1:]}
rx = re.compile(rb"((?:[\x20-\x7e]\x00){4,})")
found = {}
for path in GAME.rglob("*.package"):
    if not re.search(r"(Simulation|Client).*Build\d|SimulationPreload", path.name):
        continue
    try:
        pk = Package(str(path))
    except Exception:
        continue
    for e in pk.entries:
        if e[0] == 0x034AEECB and e[2] in wanted and e[2] not in found:
            m = rx.search(pk.read(e)[:200])
            found[e[2]] = m.group(1).decode("utf-16-le") if m else "?"
    if len(found) == len(wanted):
        break
for part in sorted(wanted):
    print("{} (0x{:X}): {}".format(part, part, found.get(part, "not found")))
