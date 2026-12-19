"""Extract the x86_64 slice from a Mach-O universal (fat) binary and check its SHA-256.
Usage: python thin_x86_64.py <fat input> <output>
"""
import hashlib, struct, sys

EXPECTED = "2eafc3c79c7f41a8afbfbeaaf23ee5dab5ad5bda55ec8e54dbc0ddf1d20ce630"  # iTunes 12.8.3 CoreADI x86_64

src, dst = sys.argv[1], sys.argv[2]
data = open(src, "rb").read()
magic, n = struct.unpack(">II", data[:8])
if magic != 0xCAFEBABE:
    sys.exit("not a universal Mach-O file")
for i in range(n):
    cputype, _sub, off, size, _align = struct.unpack(">iiIII", data[8 + i * 20: 28 + i * 20])
    if cputype == 0x01000007:  # CPU_TYPE_X86_64
        out = data[off:off + size]
        digest = hashlib.sha256(out).hexdigest()
        if digest != EXPECTED:
            sys.exit(f"unexpected SHA-256 {digest} - not the iTunes 12.8.3 CoreADI")
        open(dst, "wb").write(out)
        print("OK", dst, digest)
        break
else:
    sys.exit("no x86_64 slice found")
