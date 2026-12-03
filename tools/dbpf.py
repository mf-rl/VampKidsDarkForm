"""Minimal read-only DBPF 2.x reader for research (Sims 4 .package files).

Usage:
    py -3.12 tools/dbpf.py types  <package>
    py -3.12 tools/dbpf.py grep   <package> <regex> [--type 0xXXXXXXXX] [--out DIR]
"""
import re
import struct
import sys
import zlib
from pathlib import Path


def refpack(data):
    """Decompress EA RefPack (type 0xFFFF / 0xFFFE)."""
    flags = data[0]
    pos = 2
    size_len = 4 if (flags & 0x80) else 3
    out_size = int.from_bytes(data[pos:pos + size_len], "big")
    pos += size_len
    out = bytearray()
    while pos < len(data):
        c = data[pos]
        pos += 1
        if c < 0x80:
            b = data[pos]; pos += 1
            plen = c & 3
            out += data[pos:pos + plen]; pos += plen
            rl = ((c & 0x1C) >> 2) + 3
            off = ((c & 0x60) << 3) + b + 1
        elif c < 0xC0:
            b1, b2 = data[pos], data[pos + 1]; pos += 2
            plen = (b1 >> 6) & 3
            out += data[pos:pos + plen]; pos += plen
            rl = (c & 0x3F) + 4
            off = ((b1 & 0x3F) << 8) + b2 + 1
        elif c < 0xE0:
            b1, b2, b3 = data[pos], data[pos + 1], data[pos + 2]; pos += 3
            plen = c & 3
            out += data[pos:pos + plen]; pos += plen
            rl = ((c & 0x0C) << 6) + b3 + 5
            off = ((c & 0x10) << 12) + (b1 << 8) + b2 + 1
        elif c < 0xFC:
            plen = ((c & 0x1F) << 2) + 4
            out += data[pos:pos + plen]; pos += plen
            continue
        else:
            plen = c & 3
            out += data[pos:pos + plen]; pos += plen
            continue
        for _ in range(rl):
            out.append(out[-off])
    return bytes(out[:out_size])


class Package:
    def __init__(self, path):
        self.path = path
        self.f = open(path, "rb")
        h = self.f.read(96)
        assert h[:4] == b"DBPF", "not DBPF"
        count = struct.unpack_from("<I", h, 36)[0]
        index_size = struct.unpack_from("<I", h, 44)[0]
        index_pos = struct.unpack_from("<I", h, 40)[0]
        if struct.unpack_from("<I", h, 60)[0] != 0 or index_pos == 0:
            index_pos = struct.unpack_from("<Q", h, 64)[0]
        self.f.seek(index_pos)
        idx = self.f.read(index_size if index_size else count * 32 + 4)
        flags = struct.unpack_from("<I", idx, 0)[0]
        p = 4
        const = []
        for bit in (0, 1, 2):
            if flags & (1 << bit):
                const.append(struct.unpack_from("<I", idx, p)[0]); p += 4
            else:
                const.append(None)
        self.entries = []
        for _ in range(count):
            vals = []
            for i in range(3):
                if const[i] is not None:
                    vals.append(const[i])
                else:
                    vals.append(struct.unpack_from("<I", idx, p)[0]); p += 4
            t, g, ih = vals
            if flags & (1 << 2) == 0 or True:
                pass
            # instance lo comes next (always present in layout order)
            il, off, size, mem, comp = struct.unpack_from("<IIIIH", idx, p)
            p += 18
            p += 2  # committed
            self.entries.append(
                (t, g, (ih << 32) | il, off, size & 0x7FFFFFFF, mem, comp)
            )

    def read(self, e):
        t, g, i, off, size, mem, comp = e
        self.f.seek(off)
        d = self.f.read(size)
        if comp == 0x0000:
            return d
        if comp == 0x5A42:
            return zlib.decompress(d)
        if comp in (0xFFFF, 0xFFFE):
            return refpack(d)
        raise ValueError("compression %#x" % comp)


def main():
    cmd, path = sys.argv[1], sys.argv[2]
    pk = Package(path)
    if cmd == "types":
        from collections import Counter
        for t, n in Counter(e[0] for e in pk.entries).most_common():
            print("%08X %d" % (t, n))
    elif cmd == "grep":
        rx = re.compile(sys.argv[3].encode(), re.I)
        want = None
        out = None
        if "--type" in sys.argv:
            want = int(sys.argv[sys.argv.index("--type") + 1], 16)
        if "--out" in sys.argv:
            out = Path(sys.argv[sys.argv.index("--out") + 1]); out.mkdir(parents=True, exist_ok=True)
        for e in pk.entries:
            if want is not None and e[0] != want:
                continue
            try:
                d = pk.read(e)
            except Exception as ex:
                continue
            if rx.search(d):
                print("%08X:%08X:%016X %d" % (e[0], e[1], e[2], len(d)))
                if out:
                    (out / ("%08X_%08X_%016X.bin" % e[:3])).write_bytes(d)


if __name__ == "__main__":
    main()
