import argparse
import hashlib
import zlib
from pathlib import Path

MAGIC = b'EPZ1'

def compress(data):
    return MAGIC + hashlib.sha256(data).digest() + zlib.compress(data, level=9)

def decompress(data):
    if len(data) < 36 or data[:4] != MAGIC:
        raise ValueError("Invalid archive")
    try:
        raw = zlib.decompress(data[36:])
    except zlib.error as exc:
        raise ValueError("Damaged archive") from exc
    if hashlib.sha256(raw).digest() != data[4:36]:
        raise ValueError("Checksum mismatch")
    return raw

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["compress", "decompress"])
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    raw = args.source.read_bytes()
    result = compress(raw) if args.action == "compress" else decompress(raw)
    with args.destination.open("xb") as out:
        out.write(result)
    print(f"{len(raw)} -> {len(result)} bytes")

if __name__ == "__main__":
    main()
