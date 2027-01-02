#!/usr/bin/env python3
"""Builds a patched copy of Greenlight for keyboard and mouse play, and prints its path.

The installed Flatpak is never modified. The copy is rebuilt by itself when Greenlight is
updated or when this file changes. If anything goes wrong, xbox.sh starts the original app.
"""
import hashlib
import json
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

# Mouse speed in games: a whole number, 1 (slow) to 10 (Greenlight's own speed, far too fast).
MOUSE_SPEED = 4

APP = "io.github.unknownskl.greenlight"
COPY = Path.home() / ".local/share/rice/greenlight"

# (what to look for, what to write instead, how many times it must be found)
PATCHES = [
    # Greenlight multiplies every mouse movement by 10, without any setting
    (rb"10\*this\._mouseState([XY])", rb"%d*this._mouseState\1" % MOUSE_SPEED, 4),
    # The top bar shows at every mouse movement: keep it hidden while the game holds the mouse
    (rb"Date\.now\(\)-(\w+)>=2e3\?", rb"document.pointerLockElement||Date.now()-\1>=2e3?", 1),
]


def patch_asar(path):
    """An .asar is one big file: a JSON table of contents, then the files one after the other.
    The patched file is added at the end, and the table points to it."""
    data = path.read_bytes()
    _, header_size, _, json_size = struct.unpack("<4I", data[:16])
    table = json.loads(data[16:16 + json_size])
    body = data[8 + header_size:]

    chunks = table["files"]["app"]["files"]["_next"]["files"]["static"]["files"]["chunks"]["files"]
    found = []
    for entry in chunks.values():
        if "offset" in entry:
            start = int(entry["offset"])
            code = body[start:start + entry["size"]]
            if b"component_streamcomponent_gamebar" in code and b"_mouseStateX" in code:
                found.append((entry, code))
    if len(found) != 1:
        sys.exit(f"patch.py: expected 1 file to patch, found {len(found)}")

    entry, code = found[0]
    for pattern, new, expected in PATCHES:
        code, count = re.subn(pattern, new, code)
        if count != expected:
            sys.exit(f"patch.py: {pattern.decode()} found {count} times instead of {expected}")

    entry["offset"], entry["size"] = str(len(body)), len(code)
    if "integrity" in entry:
        block = entry["integrity"]["blockSize"]
        entry["integrity"]["hash"] = hashlib.sha256(code).hexdigest()
        entry["integrity"]["blocks"] = [hashlib.sha256(code[i:i + block]).hexdigest()
                                        for i in range(0, len(code), block)]

    text = json.dumps(table, separators=(",", ":"), ensure_ascii=False).encode()
    padded = text + b"\0" * (-len(text) % 4)
    header = struct.pack("<4I", 4, len(padded) + 8, len(padded) + 4, len(text)) + padded
    path.write_bytes(header + body + code)


def main():
    if MOUSE_SPEED not in range(1, 11):
        sys.exit("patch.py: MOUSE_SPEED must be a whole number from 1 to 10")
    installed = Path(subprocess.run(["flatpak", "info", "--show-location", APP],
                                    check=True, capture_output=True, text=True).stdout.strip())
    # Changes with each Greenlight version and each edit of this file
    stamp = installed.name + " " + hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    stamp_file = COPY / ".patched-from"
    if not (stamp_file.is_file() and stamp_file.read_text() == stamp):
        new = COPY.with_name("greenlight.new")
        shutil.rmtree(new, ignore_errors=True)
        new.parent.mkdir(parents=True, exist_ok=True)
        # reflink: on btrfs the copy shares its data with the original, so it takes almost no space
        subprocess.run(["cp", "-r", "--preserve=mode,links", "--reflink=auto",
                        installed / "files", new], check=True)
        patch_asar(new / "main/resources/app.asar")
        (new / ".patched-from").write_text(stamp)
        shutil.rmtree(COPY, ignore_errors=True)
        new.rename(COPY)
    print(COPY)


if __name__ == "__main__":
    main()
