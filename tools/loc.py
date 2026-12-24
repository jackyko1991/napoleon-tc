"""Read and write Total War .loc string tables."""
import struct
from dataclasses import dataclass

HEADER = struct.Struct("<2s3sBII")  # BOM, "LOC", 0, version, entry count


@dataclass
class LocEntry:
    key: str
    text: str
    flag: int = 1


def _read_str(data: bytes, pos: int) -> tuple[str, int]:
    (units,) = struct.unpack_from("<H", data, pos)
    end = pos + 2 + units * 2
    return data[pos + 2:end].decode("utf-16-le", "surrogatepass"), end


def _write_str(text: str) -> bytes:
    raw = text.encode("utf-16-le", "surrogatepass")
    if len(raw) // 2 > 0xFFFF:
        raise ValueError("string too long for .loc")
    return struct.pack("<H", len(raw) // 2) + raw


def parse(data: bytes) -> list[LocEntry]:
    bom, magic, zero, version, count = HEADER.unpack_from(data)
    if (bom, magic, zero, version) != (b"\xff\xfe", b"LOC", 0, 1):
        raise ValueError("not a version 1 .loc file")
    pos, out = HEADER.size, []
    for _ in range(count):
        key, pos = _read_str(data, pos)
        text, pos = _read_str(data, pos)
        out.append(LocEntry(key, text, data[pos]))
        pos += 1
    if pos != len(data):
        raise ValueError("trailing data in .loc file")
    return out


def dump(entries: list[LocEntry]) -> bytes:
    body = b"".join(_write_str(e.key) + _write_str(e.text) + bytes([e.flag]) for e in entries)
    return HEADER.pack(b"\xff\xfe", b"LOC", 0, 1, len(entries)) + body
