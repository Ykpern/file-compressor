import argparse
import hashlib
import io
import os
import tempfile
import zlib
from pathlib import Path
MAGIC = b'EPZ1'
CHUNK_SIZE = 64 * 1024
DEFAULT_LIMIT = 64 * 1024 * 1024

def compress(data):
    return MAGIC + hashlib.sha256(data).digest() + zlib.compress(data, level=9)

def inflate(source, target, max_output_bytes=DEFAULT_LIMIT, digest=None):
    """Decode exactly one zlib stream in bounded chunks, rejecting extra bytes."""
    if type(max_output_bytes) is not int or max_output_bytes < 0:
        raise ValueError('Output limit must be a nonnegative integer')
    decoder = zlib.decompressobj()
    written = 0
    try:
        while chunk := source.read(CHUNK_SIZE):
            if decoder.eof:
                raise ValueError('Trailing archive data')
            while chunk:
                raw = decoder.decompress(chunk, min(CHUNK_SIZE, max_output_bytes - written + 1))
                written += len(raw)
                if written > max_output_bytes:
                    raise ValueError('Decompressed output exceeds limit')
                target.write(raw)
                if digest is not None:
                    digest.update(raw)
                if decoder.unused_data:
                    raise ValueError('Trailing archive data')
                chunk = decoder.unconsumed_tail
        # A complete stream must contain the end marker and checksum.
        if not decoder.eof:
            raise ValueError('Truncated archive')
    except zlib.error as exc:
        raise ValueError('Damaged archive') from exc
    return written


def restore_stream(source, target, max_output_bytes=DEFAULT_LIMIT):
    header = source.read(36)
    if len(header) != 36 or header[:4] != MAGIC:
        raise ValueError('Invalid archive')
    digest = hashlib.sha256()
    written = inflate(source, target, max_output_bytes, digest)
    if digest.digest() != header[4:]:
        raise ValueError('Checksum mismatch')
    return written


def decompress(data, max_output_bytes=DEFAULT_LIMIT):
    target = io.BytesIO()
    restore_stream(io.BytesIO(data), target, max_output_bytes)
    return target.getvalue()


def encode_stream(source, target):
    """Write EPZ1 with a placeholder digest, then backpatch it after compression."""
    target.write(MAGIC + bytes(32))
    encoder = zlib.compressobj(level=9)
    digest = hashlib.sha256()
    read = 0
    while chunk := source.read(CHUNK_SIZE):
        read += len(chunk)
        digest.update(chunk)
        target.write(encoder.compress(chunk))
    target.write(encoder.flush())
    size = target.tell()
    target.seek(4)
    target.write(digest.digest())
    target.seek(size)
    return read, size


def convert_file(action, source, destination, max_output_bytes=DEFAULT_LIMIT):
    """Stage a complete verified file; publish without replacing an existing path."""
    source, destination = Path(source), Path(destination)
    if action not in ('compress', 'decompress'):
        raise ValueError('Unknown action')
    temp = None
    try:
        with source.open('rb') as inp, tempfile.NamedTemporaryFile(
                mode='w+b', dir=destination.parent, prefix='.archive-', delete=False) as out:
            temp = Path(out.name)
            if action == 'compress':
                sizes = encode_stream(inp, out)
            else:
                sizes = (os.fstat(inp.fileno()).st_size, restore_stream(inp, out, max_output_bytes))
            out.flush()
            os.fsync(out.fileno())
        # Windows rename and POSIX hard-link creation both refuse an existing target.
        # Neither uses a racy exists()/replace() pair.
        if os.name == 'nt':
            os.rename(temp, destination)
        else:
            os.link(temp, destination)
        return sizes
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['compress', 'decompress'])
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--max-output-bytes', type=int, default=DEFAULT_LIMIT,
                        help='Maximum restored bytes (default: 64 MiB)')
    args = parser.parse_args()
    try:
        original, converted = convert_file(args.action, args.source, args.destination, args.max_output_bytes)
        print(f'{original} -> {converted} bytes')
    except (ValueError, OSError) as exc:
        parser.exit(2, f'Archive error: {exc}\n')
if __name__ == '__main__':
    main()
