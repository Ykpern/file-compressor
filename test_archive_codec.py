from archive_codec import compress, decompress
data = b'engineering' * 1000
assert decompress(compress(data)) == data
assert len(compress(data)) < len(data)
damaged = bytearray(compress(data))
damaged[5] ^= 1
try:
    decompress(damaged)
except ValueError:
    pass
else:
    raise AssertionError('Corruption accepted')
print('3 checks passed')
