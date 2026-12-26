"""Build an archive inventory from multiple text entries, verify each round trip, and compare compression efficiency across files."""
import hashlib
from app import compress, decompress

def run(data):
    rows = []
    if not data['files']:
        raise ValueError('At least one file required')
    for name, text in data['files'].items():
        raw = text.encode('utf-8')
        archive = compress(raw)
        restored = decompress(archive)
        if restored != raw:
            raise ValueError('Round trip failed')
        rows.append({'name': name, 'original': len(raw), 'compressed': len(archive), 'sha256': hashlib.sha256(raw).hexdigest(), 'verified': True})
    original = sum((r['original'] for r in rows))
    packed = sum((r['compressed'] for r in rows))
    return {'files': rows, 'original_bytes': original, 'archive_bytes': packed, 'savings_percent': round(100 * (1 - packed / original), 2) if original else 0}
