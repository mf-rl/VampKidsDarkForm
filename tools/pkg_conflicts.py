"""List tuning resources defined in more than one package of a folder (load-order conflicts).
   py -3.12 tools/pkg_conflicts.py <folder>"""
import collections
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from dbpf import Package

keys = collections.defaultdict(list)
for f in sorted(Path(sys.argv[1]).rglob("*.package")):
    pk = Package(str(f))
    for e in pk.entries:
        if e[0] == 0x545AC67A:  # skip SimData
            continue
        keys[(e[0], e[2])].append((f.name, pk.read(e)))
for (rtype, inst), versions in keys.items():
    if len(versions) > 1:
        m = re.search(rb'n="([^"]+)"', versions[0][1][:400])
        print("%08X %016X %s" % (rtype, inst, m.group(1).decode() if m else "?"))
        for name, data in versions:
            print("    %-60s %6d bytes, <E>CHILD</E>: %s" % (name, len(data), b"<E>CHILD</E>" in data))
