import sys
sys.path.insert(0, 'tools')
from dbpf import Package
pk = Package(sys.argv[1])
seen = {}
for e in pk.entries:
    if e[0] in seen: continue
    seen[e[0]] = 1
    try: d = pk.read(e)
    except Exception as ex: d = repr(ex).encode()
    print("%08X g=%08X i=%016X size=%d: %r" % (e[0], e[1], e[2], len(d), d[:100]))
