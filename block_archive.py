"""Chunked archive with per-block checksums and deduplication."""

import hashlib
import zlib

def pack_blocks(files, block_size=32):
    if not 1 <= block_size <= 65536:
        raise ValueError("Invalid block size")
    blocks, manifest = {}, {}
    for name, text in files.items():
        raw = text.encode("utf-8")
        refs = []
        for offset in range(0, len(raw), block_size):
            chunk = raw[offset:offset + block_size]
            digest = hashlib.sha256(chunk).hexdigest()
            blocks.setdefault(digest, zlib.compress(chunk))
            refs.append(digest)
        manifest[name] = refs
    return blocks, manifest

def restore_files(blocks, manifest):
    restored = {}
    for name, refs in manifest.items():
        pieces = []
        for ref in refs:
            chunk = zlib.decompress(blocks[ref])
            if hashlib.sha256(chunk).hexdigest() != ref:
                raise ValueError("Corrupted block")
            pieces.append(chunk)
        restored[name] = b"".join(pieces).decode("utf-8")
    return restored

def analyze(data):
    blocks, manifest = pack_blocks(data["files"])
    restored = restore_files(blocks, manifest)
    return {"unique_blocks": len(blocks), "references": sum(map(len, manifest.values())),
            "stored_bytes": sum(map(len, blocks.values())), "verified": restored == data["files"]}
