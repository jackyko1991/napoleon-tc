"""Read and write Total War PFH0 pack files (Empire, Napoleon)."""
import struct
from dataclasses import dataclass
from pathlib import Path

HEADER = struct.Struct("<4s5I")
MAGIC = b"PFH0"
BOOT, RELEASE, PATCH, MOD, MOVIE = 0, 1, 2, 3, 4


@dataclass(frozen=True)
class Entry:
    offset: int
    size: int


class Pack:
    """Read-only view of a pack; file bodies are loaded on demand."""

    def __init__(self, path):
        self.path = Path(path)
        self.entries: dict[str, Entry] = {}
        with open(self.path, "rb") as fh:
            magic, self.type, _, deps_size, count, index_size = HEADER.unpack(fh.read(HEADER.size))
            if magic != MAGIC:
                raise ValueError(f"{path}: expected PFH0, found {magic!r}")
            fh.seek(deps_size, 1)
            index = fh.read(index_size)
            offset = fh.tell()
        pos = 0
        for _ in range(count):
            (size,) = struct.unpack_from("<I", index, pos)
            end = index.index(0, pos + 4)
            self.entries[index[pos + 4:end].decode("latin-1")] = Entry(offset, size)
            offset += size
            pos = end + 1
        if pos != index_size or offset != self.path.stat().st_size:
            raise ValueError(f"{path}: index does not match the file size")

    def read(self, name: str) -> bytes:
        entry = self.entries[name]
        with open(self.path, "rb") as fh:
            fh.seek(entry.offset)
            return fh.read(entry.size)


def build(files: dict[str, bytes], pack_type: int = MOVIE) -> bytes:
    """MOVIE packs are loaded at startup, after the patch packs. MOD packs come after the game has read localisation.loc."""
    names = sorted(files, key=str.lower)
    index = b"".join(struct.pack("<I", len(files[n])) + n.encode("ascii") + b"\0" for n in names)
    return HEADER.pack(MAGIC, pack_type, 0, 0, len(names), len(index)) + index + b"".join(files[n] for n in names)
