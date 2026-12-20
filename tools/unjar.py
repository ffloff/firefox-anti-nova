# Extract Mozilla "optimized" jars (omni.ja): central directory sits at the
# start of the file, which normal zip tools reject.
#
# python -I unjar.py <omni.ja> <target folder>         everything
# python -I unjar.py <omni.ja> <target folder> --css   only the browser UI stylesheets
import os, struct, sys, zlib

src, dst = sys.argv[1], sys.argv[2]
css_only = "--css" in sys.argv[3:]
data = open(src, "rb").read()
eocd = data.rfind(b"PK\x05\x06")
_, _, _, _, count, cd_size, cd_off, _ = struct.unpack("<4sHHHHIIH", data[eocd:eocd + 22])

pos, n = cd_off, 0
root = os.path.abspath(dst)
for _ in range(count):
    (sig, _, _, _, method, _, _, _, csize, usize, nlen, xlen, clen,
     _, _, _, loff) = struct.unpack("<IHHHHHHIIIHHHHHII", data[pos:pos + 46])
    assert sig == 0x02014B50
    name = data[pos + 46:pos + 46 + nlen].decode("utf-8")
    pos += 46 + nlen + xlen + clen

    if css_only and not ("/skin/" in name and name.endswith(".css")):
        continue

    lnlen, lxlen = struct.unpack("<HH", data[loff + 26:loff + 30])
    start = loff + 30 + lnlen + lxlen
    raw = data[start:start + csize]

    out = os.path.abspath(os.path.join(dst, name))
    if not out.startswith(root + os.sep):
        raise SystemExit("unsafe path: " + name)
    if name.endswith("/"):
        os.makedirs(out, exist_ok=True)
        continue
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if method == 0:
        body = raw
    elif method == 8:
        body = zlib.decompress(raw, -15)
    else:
        raise SystemExit(f"unknown method {method} for {name}")
    with open(out, "wb") as f:
        f.write(body)
    n += 1

print(src, "->", dst, n, "files")
