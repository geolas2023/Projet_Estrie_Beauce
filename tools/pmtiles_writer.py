# Écrivain PMTiles v3 minimal (pur Python) — tuiles raster
import gzip, json, struct, hashlib, os

def zxy_to_tileid(z, x, y):
    acc = ((1 << (2 * z)) - 1) // 3
    n = 1 << z
    d = 0
    s = n >> 1
    while s > 0:
        rx = 1 if (x & s) else 0
        ry = 1 if (y & s) else 0
        d += s * s * ((3 * rx) ^ ry)
        if ry == 0:
            if rx == 1:
                x = n - 1 - x
                y = n - 1 - y
            x, y = y, x
        s >>= 1
    return acc + d

def _varint(v, out):
    while v >= 0x80:
        out.append((v & 0x7F) | 0x80); v >>= 7
    out.append(v)

def serialize_dir(entries):
    out = bytearray(); _varint(len(entries), out)
    last = 0
    for e in entries: _varint(e[0] - last, out); last = e[0]
    for e in entries: _varint(e[3], out)
    for e in entries: _varint(e[2], out)
    for i, e in enumerate(entries):
        if i > 0 and e[1] == entries[i-1][1] + entries[i-1][2]: _varint(0, out)
        else: _varint(e[1] + 1, out)
    return gzip.compress(bytes(out), mtime=0)

class PMTilesWriter:
    """Ajouter les tuiles dans n'importe quel ordre ; finalize() trie, déduplique et écrit."""
    TILE_TYPES = {'png': 2, 'jpg': 3, 'webp': 4}
    def __init__(self, path, tile_type='webp'):
        self.path = path; self.tile_type = self.TILE_TYPES[tile_type]
        self.tmp_path = path + '.tmp'; self.tmp = open(self.tmp_path, 'wb')
        self.recs = []; self.off = 0; self.zs = set()
    def add(self, z, x, y, data):
        self.tmp.write(data)
        self.recs.append((zxy_to_tileid(z, x, y), self.off, len(data), hashlib.md5(data).digest()))
        self.off += len(data); self.zs.add(z)
    def finalize(self, bounds, metadata):
        self.tmp.close()
        if not self.recs:
            os.remove(self.tmp_path); return 0
        self.recs.sort()
        data_path = self.path + '.data'
        entries = []; seen = {}; doff = 0
        with open(self.tmp_path, 'rb') as src, open(data_path, 'wb') as dst:
            for tid, toff, ln, h in self.recs:
                if h in seen:
                    off = seen[h]
                else:
                    src.seek(toff); dst.write(src.read(ln)); off = doff; seen[h] = off; doff += ln
                if entries and entries[-1][1] == off and entries[-1][0] + entries[-1][3] == tid:
                    e = entries[-1]; entries[-1] = (e[0], e[1], e[2], e[3] + 1)
                else:
                    entries.append((tid, off, ln, 1))
        os.remove(self.tmp_path)
        # répertoires : racine seule si elle tient, sinon feuilles
        root = serialize_dir(entries); leaves = b''
        if 127 + len(root) > 16384:
            leaf_size = 4096
            while True:
                leaf_entries = []; parts = []; loff = 0
                for i in range(0, len(entries), leaf_size):
                    chunk = entries[i:i + leaf_size]; b = serialize_dir(chunk)
                    parts.append(b); leaf_entries.append((chunk[0][0], loff, len(b), 0)); loff += len(b)
                root = serialize_dir(leaf_entries)
                if 127 + len(root) <= 16384: break
                leaf_size *= 2
            leaves = b''.join(parts)
        meta = gzip.compress(json.dumps(metadata).encode('utf-8'), mtime=0)
        root_off = 127; meta_off = root_off + len(root); leaf_off = meta_off + len(meta)
        data_off = leaf_off + len(leaves); data_len = doff
        minz, maxz = min(self.zs), max(self.zs)
        w, s, e, n = bounds
        e7 = lambda v: int(round(v * 1e7))
        hdr = b'PMTiles' + bytes([3]) + struct.pack('<QQQQQQQQ', root_off, len(root), meta_off, len(meta), leaf_off, len(leaves), data_off, data_len)
        hdr += struct.pack('<QQQ', sum(x[3] for x in entries), len(entries), len(seen))
        hdr += bytes([1, 2, 1, self.tile_type, minz, maxz])
        hdr += struct.pack('<iiii', e7(w), e7(s), e7(e), e7(n))
        hdr += bytes([min(maxz, max(minz, (minz + maxz) // 2))]) + struct.pack('<ii', e7((w + e) / 2), e7((s + n) / 2))
        assert len(hdr) == 127, len(hdr)
        with open(self.path, 'wb') as f:
            f.write(hdr); f.write(root); f.write(meta); f.write(leaves)
            with open(data_path, 'rb') as d:
                while True:
                    b = d.read(1 << 22)
                    if not b: break
                    f.write(b)
        os.remove(data_path)
        return os.path.getsize(self.path)
