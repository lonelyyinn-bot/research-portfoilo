"""Favicon images drawn in pure Python (no image libraries needed).

The design matches static/favicon.svg: a red square with a black edge and a
white square outline in the middle.
"""

import struct
import zlib

RED = (0xC4, 0x00, 0x00)
BLACK = (0x00, 0x00, 0x00)
WHITE = (0xFF, 0xFF, 0xFF)


def _colour(x, y):
    """Colour at a point of the 32x32 design (same shapes as favicon.svg)."""
    if x < 1 or y < 1 or x > 31 or y > 31:
        return BLACK
    outer = 4.5 <= x <= 27.5 and 4.5 <= y <= 27.5
    inner = 7.5 < x < 24.5 and 7.5 < y < 24.5
    return WHITE if outer and not inner else RED


def _chunk(kind, data):
    return (struct.pack(">I", len(data)) + kind + data
            + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))


def png(size):
    scale = size / 32
    rows = []
    for y in range(size):
        row = bytearray([0])  # filter type 0
        for x in range(size):
            row.extend(_colour((x + 0.5) / scale, (y + 0.5) / scale))
        rows.append(bytes(row))
    header = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)  # 8-bit RGB
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", header)
            + _chunk(b"IDAT", zlib.compress(b"".join(rows), 9)) + _chunk(b"IEND", b""))


def favicon_ico(sizes=(16, 32, 48)):
    """ICO file holding PNG images (supported by every current browser)."""
    images = [png(size) for size in sizes]
    offset = 6 + 16 * len(images)
    out = struct.pack("<HHH", 0, 1, len(images))
    for size, data in zip(sizes, images):
        out += struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
    return out + b"".join(images)
