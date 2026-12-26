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
