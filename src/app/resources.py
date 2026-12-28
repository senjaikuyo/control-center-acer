"""Read the files embedded in a .NET program, without running it.

Only what WPF uses for artwork is handled: ".resources" tables (version 2)
with byte array and stream entries.
"""

import struct
from urllib.parse import unquote

MAGIC = b"\xce\xca\xef\xbe"
BYTES, STREAM = 0x20, 0x21


def _int(data, pos):
    return struct.unpack_from("<i", data, pos)[0], pos + 4


def _length(data, pos):
    """A 7-bit encoded number, as .NET writes string lengths."""
    value = 0
    for shift in range(0, 35, 7):
        byte = data[pos]
        pos += 1
        value |= (byte & 0x7F) << shift
        if byte < 0x80:
            return value, pos
    raise ValueError("number too long")


def _table(data, start):
    """Yield (name, content) from the table that starts at `start`."""
    _, pos = _int(data, start + len(MAGIC))  # header version
    skip, pos = _int(data, pos)
    version, pos = _int(data, pos + skip)
    count, pos = _int(data, pos)
    types, pos = _int(data, pos)
    if version != 2 or not 0 < count < 100_000 or not 0 <= types < 1000:
        raise ValueError("not a resource table")
    for _ in range(types):
        length, pos = _length(data, pos)
        pos += length
    pos += -(pos - start) % 8
    pos += 4 * count  # name hashes
    positions = struct.unpack_from(f"<{count}i", data, pos)
    data_section, names = _int(data, pos + 4 * count)
    for position in positions:
        length, pos = _length(data, names + position)
        name = data[pos:pos + length].decode("utf-16-le")
        offset, _ = _int(data, pos + length)
        kind, pos = _length(data, start + data_section + offset)
        if kind not in (BYTES, STREAM):
            continue
        size, pos = _int(data, pos)
        if not 0 <= size <= len(data) - pos:
            raise ValueError("entry runs past the end")
        yield unquote(name), data[pos:pos + size]


def read(data):
    """All embedded files in `data`, as {name: bytes}."""
    found = {}
    start = data.find(MAGIC)
    while start >= 0:
        try:
            found.update(_table(data, start))
        except (ValueError, IndexError, struct.error):
            pass  # the magic number also occurs outside resource tables
        start = data.find(MAGIC, start + 1)
    return found
