# File Compressor

[![Tests](https://github.com/Ykpern/file-compressor/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/file-compressor/actions/workflows/tests.yml)

A small archive format is a useful way to study what actually happens between a byte stream and a compressed file. This project makes both compression and integrity checking visible instead of treating them as a black box.

## How it works

The core codec prefixes the zlib payload with a format marker and SHA-256 digest. The inventory workflow checks each round trip and totals the stored sizes. The independent block archive splits text into fixed-size chunks, hashes them, stores identical chunks only once and reconstructs files from ordered references. Its byte count excludes manifest overhead, so it is not directly a full archive size comparison.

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

## Getting started

**Requirements:** Python 3.12 (CI version). The repository has no third-party package installation step.

```sh
git clone https://github.com/Ykpern/file-compressor.git
cd file-compressor
```

Run the complete example without starting a server:

```sh
python report_cli.py --input examples/scenario.json --output report.json
```

For the interactive workbench, start the local service:

```sh
python server.py --port 8000
```

Visit <http://127.0.0.1:8000>. The page loads a sample scenario, lets you edit its JSON, sends it to the local workflow and displays the returned report. Use the export feature to save a JSON result.

### Standalone domain tool

Compress and restore the committed README as a binary file. Choose unused destination names; the codec refuses to overwrite files.

```sh
python archive_codec.py compress README.md demo.cmp
python archive_codec.py decompress demo.cmp restored.md
```

## Input and sample results

The `files` object maps names to UTF-8 text. The original codec also accepts arbitrary file bytes through its standalone CLI.

| Field | Shape in the fixture |
| --- | --- |
| `files` | object (2 keys) |

The shipped input in `examples/scenario.json` is reproduced below.

```json
{
  "files": {
    "repeat.txt": "Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering Engineering ",
    "notes.txt": "A tiny sample."
  }
}
```

### What to look for in the report

The values below come from an actual local run of the shipped fixture. Arrays and long objects are summarized where necessary; the full command output contains every field. Timings, random IDs or platform-dependent measurements can vary.

| Result field | Meaning | Sample result |
| --- | --- | --- |
| `savings_percent` | Whole-file archive savings | `83.51` |
| `engineering_analysis.unique_blocks` | Distinct chunks actually stored | `5` |
| `engineering_analysis.verified` | Reconstructed text matches the input | `true` |

The `engineering_analysis` section comes from `block_archive.py`. It uses the assumptions described in the implementation notes above.

### Experiment

Add repeated and then random-looking text to `files`; compare chunk reference count, unique blocks and the whole-file compression result.

## Repository map

| File or directory | Responsibility |
| --- | --- |
| [`archive_codec.py`](archive_codec.py) | Encode and verify archives. |
| [`archive_inventory.py`](archive_inventory.py) | Parse the current scenario and assemble the primary and independent reports. |
| [`block_archive.py`](block_archive.py) | Hash and deduplicate blocks. |
| [`examples/scenario.json`](examples/scenario.json) | Reproducible input used by the report and tests. |
| `report_cli.py` | Offline JSON entry point, validation and optional atomic report output. |
| `server.py` | Loopback HTTP API and static workbench assets. |
| `client.py` | Local HTTP client with JSON responses and structured errors. |
| `batch_runner.py` / `examples/batch.json` | Bounded concurrent execution and its runnable input. |
| `dashboard/` | HTML, CSS and JavaScript for the scenario editor and report view. |
| `test_*` | Standalone core tests plus scenario, analysis and integration verification. |
| `.github/workflows/tests.yml` | CI commands for the repository. |

## Local API and batch execution

The service listens on loopback; it is for development rather than public deployment. While the server is running, the Python client can execute the same scenario through HTTP:

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
```

| Method | Endpoint | Behavior |
| --- | --- | --- |
| `GET` | `/api/info` | Project title and request-size metadata. |
| `GET` | `/api/scenario` | Complete sample scenario. |
| `POST` | `/api/run` | Accept one JSON scenario and return its report. |
| `POST` | `/api/batch` | Accept `{ "items": [...], "workers": 2 }` and return ordered per-scenario results. |

Example of an equivalent request in PowerShell (with the server running):

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

Run several scenarios locally without HTTP:

```sh
python batch_runner.py examples/batch.json --workers 2
```

Each batch entry includes a unique ID and a scenario object. The batch runner accepts up to sixteen scenarios and four workers, preserves input order, isolates invalid entries and includes a SHA-256 fingerprint of each successful input. No report is written unless an output path is explicitly requested.

## Tests

Core checks: Round-trip binary data, compression ratio on repetitive input and damaged checksum rejection.

The scenario and `block_archive.py` tests check sample-specific behavior, the merged report and preservation of the input. Server and client tests make real loopback HTTP requests; the batch tests cover bounded execution, order and failure isolation.

A regression check from [`test_block_archive.py`](test_block_archive.py) pins the following sample expectations (excerpt):

```python
self.assertTrue(report['verified'])
self.assertLessEqual(report['unique_blocks'], report['references'])
```

Run the same standalone test scripts configured in GitHub Actions:

```sh
python test_archive_codec.py
python test_archive_inventory.py
python test_server.py
python test_block_archive.py
python test_client.py
python test_batch_runner.py
```

## Scope and trade-offs

The block example uses in-memory UTF-8 text and demonstration chunk sizes. It is not a streaming or encrypted backup format.

A natural next step would be to streaming large files, decompression size limits and benchmark comparisons.
