#!/usr/bin/env python3
"""First Note - Badge Presentation Sprint.

Writes the pre-rendered badge presentation card to /output/entry.png.

The card itself is rendered locally by render.py (Pillow + system fonts)
and shipped in this repository as entry.png, because the grader runs this
program with `python3 -P -s` and no third-party packages: Pillow is not
installed there, and the grader image has no network access, so no image
library can be installed at grade time. Pre-rendering the card offline and
shipping the finished bytes is therefore the only way to guarantee the
graded output is pixel-identical to the reviewed artwork. This entrypoint
is therefore standard library only: it copies the shipped entry.png bytes
to the output directory and verifies them first (PNG signature, 1024x1024
dimensions, at most 1 MiB).

Only the output directory's CONTENTS are cleaned, never the directory
itself: the grader mounts /output as a volume, and removing the mount
point fails there.

Usage:
    python3 main.py                     # writes /output/entry.png
    MAKEFUN_OUTPUT_DIR=/tmp/out python3 main.py
    python3 main.py /tmp/entry.png      # write to an explicit file
"""

import os
import shutil
import struct
import sys

MAX_BYTES = 1_048_576
SIZE = 1024
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def read_and_verify(path):
    """Read the shipped image and check the gate: whole PNG, 1024x1024,
    at most 1 MiB."""
    with open(path, "rb") as handle:
        data = handle.read()
    if len(data) > MAX_BYTES:
        raise SystemExit(
            "entry.png is %d bytes, over the 1 MiB gate" % len(data))
    if data[:8] != PNG_SIGNATURE:
        raise SystemExit("entry.png is not a PNG file")
    if len(data) < 33 or data[12:16] != b"IHDR":
        raise SystemExit("entry.png has no IHDR chunk")
    width, height = struct.unpack(">II", data[16:24])
    if width != SIZE or height != SIZE:
        raise SystemExit(
            "entry.png is %dx%d, expected %dx%d"
            % (width, height, SIZE, SIZE))
    return data


def clean_contents(directory):
    """Remove everything inside `directory`, leaving the directory itself
    in place (it may be a mount point)."""
    if not os.path.isdir(directory):
        os.makedirs(directory, exist_ok=True)
        return
    for name in os.listdir(directory):
        path = os.path.join(directory, name)
        if os.path.isdir(path) and not os.path.islink(path):
            shutil.rmtree(path)
        else:
            os.unlink(path)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, "entry.png")
    data = read_and_verify(source)

    if len(sys.argv) > 1:
        out_path = sys.argv[1]
        parent = os.path.dirname(out_path)
        if parent:
            os.makedirs(parent, exist_ok=True)
    else:
        out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
        clean_contents(out_dir)
        out_path = os.path.join(out_dir, "entry.png")

    with open(out_path, "wb") as handle:
        handle.write(data)
    print("Wrote %s: %d bytes, %dx%d" % (out_path, len(data), SIZE, SIZE))


if __name__ == "__main__":
    main()
