import bz2
import concurrent.futures
import hashlib
import lzma
import struct
import urllib.request
from pathlib import Path

URL = ("https://cdnorg.d.miui.com/OS4.0.6.0.XPOMIXM/"
       "tornado_global-ota_full-OS4.0.6.0.XPOMIXM-user-17.0-b4e6289cfb.zip")
EXPECTED = {"product": None, "mi_ext": None}

def varint(data, pos):
    value = 0
    for shift in range(0, 70, 7):
        byte = data[pos]
        pos += 1
        value |= (byte & 127) << shift
        if byte < 128:
            return value, pos
    raise ValueError("Invalid protobuf varint")

def fields(data):
    pos = 0
    while pos < len(data):
        tag, pos = varint(data, pos)
        wire = tag & 7
        if wire == 0:
            value, pos = varint(data, pos)
        elif wire == 2:
            count, pos = varint(data, pos)
            value = data[pos:pos + count]
            pos += count
        elif wire in (1, 5):
            pos += 8 if wire == 1 else 4
            continue
        else:
            raise ValueError(f"Unknown wire type {wire}")
        yield tag >> 3, value

def fetch(bounds):
    start, end = bounds
    for retry in range(4):
        request = urllib.request.Request(f"{URL}?offset={start}", headers={"Range": f"bytes={start}-{end}"})
        try:
            with urllib.request.urlopen(request, timeout=45) as response:
                assert response.status == 206
                assert response.headers["Content-Range"].startswith(f"bytes {start}-{end}/")
                data = response.read()
            assert len(data) == end - start + 1
            return data
        except (OSError, AssertionError):
            if retry == 3:
                raise

def extract(name, spec, block_size, payload_base):
    size, digest = (dict(fields(dict(spec)[7]))[key] for key in (1, 2))
    destination = Path(f"tornado-{name}.img")
    if destination.exists():
        with destination.open("rb") as image:
            if hashlib.file_digest(image, "sha256").digest() == digest:
                print(f"{destination}: already verified", flush=True)
                return
    partial = destination.with_suffix(".partial")
    operations = [list(fields(raw)) for tag, raw in spec if tag == 8]
    operations.sort(key=lambda op: dict(op).get(2, 0))
    first = min(dict(op)[2] for op in operations if dict(op).get(3))
    last = max(dict(op)[2] + dict(op)[3] for op in operations if dict(op).get(3))
    chunk = 4 * 1024**2
    ranges = iter((payload_base + start, payload_base + min(start + chunk, last) - 1)
                  for start in range(first, last, chunk))
    with concurrent.futures.ThreadPoolExecutor(8) as pool, partial.open("w+b") as image:
        image.truncate(size)
        pending = []
        def enqueue():
            bounds = next(ranges, None)
            if bounds is not None:
                pending.append(pool.submit(fetch, bounds))
        for _ in range(8):
            enqueue()
        cursor = first
        buffer = b""
        for operation in operations:
            attributes = dict(operation)
            count = attributes.get(3, 0)
            kind = attributes[1]
            if not count:
                assert kind in (6, 7)
                continue
            skip = attributes[2] - cursor
            assert skip >= 0
            while len(buffer) < skip + count:
                buffer += pending.pop(0).result()
                enqueue()
            blob, buffer = buffer[skip:skip + count], buffer[skip + count:]
            cursor = attributes[2] + count
            assert hashlib.sha256(blob).digest() == attributes[8]
            data = {0: lambda b: b, 1: bz2.decompress, 8: lzma.decompress}[kind](blob)
            consumed = 0
            for tag, raw in operation:
                if tag != 6:
                    continue
                extent = dict(fields(raw))
                length = extent[2] * block_size
                image.seek(extent[1] * block_size)
                image.write(data[consumed:consumed + length])
                consumed += length
            assert consumed == len(data)
        image.seek(0)
        assert hashlib.file_digest(image, "sha256").digest() == digest
    partial.replace(destination)
    print(f"{destination}: verified {digest.hex()}", flush=True)

header = Path("donor-payload-head").read_bytes()
magic, version, manifest_size, signature_size = struct.unpack_from(">4sQQI", header)
assert magic == b"CrAU" and version == 2
manifest = list(fields(header[24:24 + manifest_size]))
base = 5559 + 24 + manifest_size + signature_size
partitions = {dict(fields(raw))[1].decode(): list(fields(raw)) for tag, raw in manifest if tag == 13}
for name in EXPECTED:
    print(f"Extracting {name}", flush=True)
    extract(name, partitions[name], dict(manifest).get(3, 4096), base)
