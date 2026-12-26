# File Compressor

A small archive format is a useful way to study what actually happens between a byte stream and a compressed file. This project makes both compression and integrity checking visible instead of treating them as a black box.

[![Tests](https://github.com/Ykpern/file-compressor/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/file-compressor/actions/workflows/tests.yml)

## Quick start

**Runtime:** Python 3.12; no external Python packages required.

```sh
git clone https://github.com/Ykpern/file-compressor.git
cd file-compressor
python report_cli.py --input examples/scenario.json --output report.json
```

The report prints UTF-8 JSON; `--output` also saves it.

### Direct domain commands

Compress and restore the committed README as a binary file. Choose unused destination names; the codec refuses to overwrite files.

```sh
python archive_codec.py compress README.md demo.cmp
python archive_codec.py decompress demo.cmp restored.md
```

## What the archive actually saves

The repetitive text file and the short note exercise two different compression conditions. The measured whole-file saving is 83.51%; the block store retains five distinct chunks and verifies reconstruction. These are separate measurements, not competing compressed-file sizes.

The `files` object maps names to UTF-8 text. The original codec also accepts arbitrary file bytes through its standalone CLI.

Fixture: [`examples/scenario.json`](examples/scenario.json). Fields — `files`: object (2 keys).

- Whole-file archive savings: `83.51` (`savings_percent`)
- Distinct chunks actually stored: `5` (`engineering_analysis.unique_blocks`)
- Reconstructed text matches the input: `true` (`engineering_analysis.verified`)

## Archive format and block references

The core codec prefixes the zlib payload with a format marker and SHA-256 digest. The inventory workflow checks each round trip and totals the stored sizes. The independent block archive splits text into fixed-size chunks, hashes them, stores identical chunks only once and reconstructs files from ordered references. Its byte count excludes manifest overhead, so it is not directly a full archive size comparison.

A checksum is useful only when restoration checks it. The block manifest preserves both order and repeated references; deduplicating storage must never deduplicate the reconstructed text.

### Block packing and verification

The flow follows `block_archive.py`: packing and restoration are separate phases; corruption is rejected before a restored block is accepted.

```mermaid
flowchart TD
    F["Named input files"] --> B["Split UTF-8 bytes into fixed blocks"]
    B --> H["SHA-256 of current block"]
    H --> D{"Digest already in block store?"}
    D -->|Yes| R["Reuse existing compressed block"]
    D -->|No| C["Compress and retain block"]
    R --> M["Append digest to file manifest"]
    C --> M
    M --> N{"Unprocessed blocks or files?"}
    N -->|Yes| B
    N -->|No| X["Read next compressed block reference in manifest order"]
    X --> V{"Restored block digest matches?"}
    V -->|No| E["Reject corrupted block"]
    V -->|Yes| P["Append verified bytes to file"]
    P --> T{"More block references?"}
    T -->|Yes| X
    T -->|No| J["Reassemble file contents"]
    J --> Q["Compare original and restored files"]
    Q --> O["Unique blocks, stored bytes and verification"]
```

### Source paths

- [`archive_codec.py`](archive_codec.py) — Encode and verify archives. Code: `compress`, `decompress`.
- [`archive_inventory.py`](archive_inventory.py) — Size and integrity report (scenario orchestration). Code: `base_run`, `run`.
- [`block_archive.py`](block_archive.py) — Hash and deduplicate blocks. Code: `pack_blocks`, `restore_files`, `analyze`.

## Try another case

Add repeated and then random-looking text to `files`; compare chunk reference count, unique blocks and the whole-file compression result.

## Check the implementation

Core checks: Round-trip binary data, compression ratio on repetitive input and damaged checksum rejection.

Commands in [GitHub Actions](.github/workflows/tests.yml):

```sh
python test_archive_codec.py
python test_archive_inventory.py
python test_server.py
python test_block_archive.py
python test_client.py
python test_batch_runner.py
python test_streaming_archive.py
```

[`test_block_archive.py`](test_block_archive.py) checks the sample invariants, including:

```python
self.assertTrue(report['verified'])
self.assertLessEqual(report['unique_blocks'], report['references'])
```

## Streaming archive I/O and restoration limits

The `EPZ1` header and SHA-256 checksum remain compatible with the original codec. [`archive_codec.py`](archive_codec.py) now processes files in 64 KiB chunks, backpatches the content digest when encoding, and verifies the digest while restoring. The decoder rejects truncated streams, trailing bytes and expansion beyond its output budget (64 MiB by default).

```sh
python archive_codec.py compress README.md demo-stream.cmp
python archive_codec.py decompress demo-stream.cmp restored-stream.md --max-output-bytes 1048576
```

Choose new output names. A temporary file in the destination directory is flushed and verified before being published with no-overwrite semantics (rename on Windows, hard-link creation on POSIX). If verification fails, the temporary file is removed and the requested destination remains absent. The block archive now applies the output budget to the reconstructed file set, including repeated references.

`test_streaming_archive.py` exercises zero-length data, exact byte limits, truncated and trailing streams, checksum corruption, repeated block references, non-overwrite behavior and file round trips. The hash detects accidental corruption; it is not a cryptographic signature or an authenticated encryption layer.

## Known limitations

The block example uses in-memory UTF-8 text and demonstration chunk sizes. It is not a streaming or encrypted backup format.

Further work: Large-file throughput benchmarks, a seekable multi-file archive format and authenticated encryption.

<details>
<summary>HTTP and batch tools — optional local interfaces</summary>

[`server.py`](server.py) and [`dashboard/`](dashboard/) provide the local editor:

```sh
python server.py --port 8000
```

Open <http://127.0.0.1:8000>; edit, run and export JSON.

In another terminal, run the [client](client.py) or [batch runner](batch_runner.py):

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
python batch_runner.py examples/batch.json --workers 2
```

- Read: `GET /api/info`, `GET /api/scenario`
- Execute: `POST /api/run`, `POST /api/batch` (body: `{"items": [...], "workers": 2}`). POST request bodies are limited to 256 KiB, with a five-second socket read timeout.
- Batch: ID + scenario per entry; 16 items, 4 workers maximum. Ordered results, isolated failures, successful-input SHA-256 fingerprints.

Raw HTTP request in PowerShell:

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

These interfaces bind to loopback for local experimentation.

</details>
