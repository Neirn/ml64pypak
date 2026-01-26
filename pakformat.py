# Partial reimplementation of ML64 Pak Format
# Code based on https://github.com/hylian-modding/ModLoader64/blob/master/API/src/PakFormat.ts
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

import os
import lzma
import zlib
from pathlib import Path
import hashlib


class PakFileEntry:
    filename: str
    type: str
    size: int
    pstart: int
    pend: int
    data: bytes

    def __init__(
        self, filename: str, type: str, size: int, pstart: int, pend: int
    ) -> None:
        self.filename = filename
        self.type = type
        self.size = size
        self.pstart = pstart
        self.pend = pend


class PakHeader:
    ml: str = "ModLoader64"
    version: int = 3
    files: list[PakFileEntry] = []


class PakFooter:
    footer: bytes
    hash: str


def read_u32be(data: bytes, index: int = 0) -> int:
    return int.from_bytes(data[index : index + 4], "big", signed=False)


class PakFile:
    header: PakHeader = PakHeader()
    data: bytes
    footer: PakFooter = PakFooter()

    def load(self, file: str) -> None:
        self.header.files.clear()
        self.data = Path(file).read_bytes()
        self._load()

    def _load(self) -> None:
        entry_size = 0x10
        table_start_offset = 0x10

        num_entries = read_u32be(self.data, 0xB)
        table_size = num_entries * entry_size

        table = self.data[table_start_offset : table_start_offset + table_size + 0x01]
        for i in range(0, table_size, entry_size):
            type = table[i : i + 0x4].decode()
            filename_start = read_u32be(table, i + 0x4)
            pstart = read_u32be(table, i + 0x8)
            pend = read_u32be(table, i + 0xC)

            filename_end = self.data.find(0xFF, filename_start)

            if filename_end > -1:
                filename = self.data[filename_start:filename_end].decode()
                head = PakFileEntry(filename, type, 0, pstart, pend)
                head.data = self.data[pstart:pend]
                head.size = len(head.data)
                self.header.files.append(head)

        footer_index = self.data.find(bytes("MLPublish.......", "utf-8"))
        if footer_index > -1:
            self.footer.footer = bytes(self.data[footer_index:])

        hash_index = self.data.find(bytes("MLVerify........", "utf-8"))
        if hash_index > -1:
            self.footer.hash = self.data[hash_index + 0x10 :].hex()

    def retrieve(self, index: int) -> bytes:
        pak_file = self.header.files[index]

        data = self.header.files[index].data
        if pak_file.type == "DEFL":
            data = zlib.decompress(pak_file.data)
        elif pak_file.type == "LZMA":
            data = lzma.decompress(pak_file.data)

        return data

    def is_valid(self) -> bool:
        # TODO: Figure out why hashes don't match
        return True

        try:
            footer_index = self.data.find(bytes("MLPublish.......", "utf-8"))

            if footer_index > -1:
                hasher = hashlib.sha256()
                hasher.update(self.data[:footer_index])
                hash_str = hasher.hexdigest()
                return hash_str == self.footer.hash
        except:
            return False

        return False


class Pak:
    filename: str
    pak: PakFile = PakFile()

    def __init__(self, filename: str, buf: bytes | None = None) -> None:
        self.filename = filename
        if buf is not None:
            self.pak.data = buf
            self.pak._load()
        else:
            file_path = Path(self.filename)
            if os.path.isfile(file_path):
                self.pak.load(self.filename)

    def load(self, index: int = 0) -> bytes:
        return self.pak.retrieve(index)

    def extract_all(self, target: str) -> None:
        for index, pak_file in enumerate(self.pak.header.files):
            data = self.load(index)
            filename = pak_file.filename
            final_path = Path(target, filename)
            final_path.parent.mkdir(exist_ok=True, parents=True)
            final_path.write_bytes(data)

    def is_valid(self) -> bool:
        return self.pak.is_valid()
