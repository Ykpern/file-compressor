# File Compressor

Compress and restore arbitrary files using zlib, a magic header and SHA-256 integrity validation.

## Run

```sh
python app.py compress README.md demo.cmp
python app.py decompress demo.cmp restored.md
```

## Test

```sh
python test_app.py
```

This educational prototype uses Python 3.10+ and the standard library.

## Design and implementation

**Domain:** File processing and archive format

Read a source file as bytes, attach a magic header and SHA-256 digest, then compress the payload using zlib. Decompression validates the header and digest before returning bytes.

## Data contract and behavior

The archive begins with EPZ1, followed by a 32-byte digest and zlib payload. Output files are created exclusively to avoid overwriting an existing file.

## Repository structure

| File | Responsibility |
|---|---|
| app.py | Core implementation and application entry point |
| README.md | Usage and project documentation |
| test_app.py | Automated functional checks |
| .github/workflows/tests.yml | GitHub Actions workflow |

## Test coverage

Round-trip binary data, compression ratio on repetitive input and damaged checksum rejection.

The test suite runs locally without third-party dependencies or production credentials. Continuous integration executes the same project-level test command.

## Engineering trade-offs and next steps

This repository is a self-contained implementation prototype. For a larger or production deployment: Streaming large files, decompression size limits and benchmark comparisons.
