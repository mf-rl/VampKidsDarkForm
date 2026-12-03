"""List CASP names matching a pattern, with age flags, across Sims 4 packages."""
import re, struct, sys
sys.path.insert(0, 'tools')
from dbpf import Package
rx = re.compile(sys.argv[1], re.I)
for path in sys.argv[2:]:
    pk = Package(path)
    for e in pk.entries:
        if e[0] != 0x034AEECB: continue
        try: d = pk.read(e)
        except Exception: continue
        ver = struct.unpack_from('<I', d, 0)[0]
        # tgi offset, then name as 7-bit length-prefixed UTF-16BE? Sims4 CASP: name is BigEndianUnicode with 7bit length prefix
        n = d[8]  # chars (<128) after version(4)+tgiOffset(4)
        name = d[9:9+2*n].decode('utf-16-le', 'replace') if n < 128 else '?'
        if rx.search(name):
            print("%s v%d %s inst=%016X" % (path.split('/')[-2], ver, name, e[2]))
