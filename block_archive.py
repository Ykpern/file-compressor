"""Chunked archive with per-block checksums and deduplication."""

import hashlib
import io
import zlib
from archive_codec import DEFAULT_LIMIT, inflate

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

def restore_files(blocks, manifest, max_output_bytes=DEFAULT_LIMIT):
    if type(max_output_bytes) is not int or max_output_bytes < 0:
        raise ValueError('Invalid restoration limit')
    restored = {}
    remaining = max_output_bytes
    for name, refs in manifest.items():
        pieces = []
        for ref in refs:
            if ref not in blocks:
                raise ValueError('Missing block')
            output = io.BytesIO()
            used = inflate(io.BytesIO(blocks[ref]), output, min(65536, remaining))
            chunk = output.getvalue()
            if hashlib.sha256(chunk).hexdigest() != ref:
                raise ValueError("Corrupted block")
            remaining -= used
            pieces.append(chunk)
        restored[name] = b"".join(pieces).decode("utf-8")
    return restored

def analyze(data):
    blocks, manifest = pack_blocks(data["files"])
    restored = restore_files(blocks, manifest)
    return {"unique_blocks": len(blocks), "references": sum(map(len, manifest.values())),
            "stored_bytes": sum(map(len, blocks.values())), "verified": restored == data["files"]}
