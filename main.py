# world-news-image-05-dec: sums up Saturday 5 December 2026's world news in one image.
#
# Pure-stdlib Python 3.13 program. The entry image (entry.png, 1024x1024) is
# an original flat-vector news infographic made for this competition: a navy
# header naming the day, then six panels, one per story, each with a category
# tag, a small illustration and a short headline. The program copies that
# image to the grader's output directory and checks the competition gate
# itself before it writes: whole PNG or JPEG, at most 1024x1024 pixels, at
# most 1 MiB. No network, no third-party packages, fully deterministic: two
# runs write byte-identical files.
#
# Run locally:  mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
# Gate limits it must satisfy: PNG or JPEG, at most 1 MiB, at most 1024x1024.

import os
import shutil
import struct
import sys

SOURCE_NAME = "entry.png"
OUTPUT_NAME = "entry.png"
MAX_BYTES = 1048576  # 1 MiB
MAX_SIDE = 1024

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
JPEG_SIGNATURE = b"\xff\xd8\xff"


def repo_path(name):
    """Path of a file shipped beside this program (the repository root)."""
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), name)


def image_dimensions(path):
    """Return (format, width, height) for a PNG or JPEG file."""
    with open(path, "rb") as handle:
        head = handle.read(2)
        handle.seek(0)
        if head == PNG_SIGNATURE[:2]:
            handle.read(8)
            length, kind = struct.unpack(">I4s", handle.read(8))
            if kind != b"IHDR" or length != 13:
                raise ValueError("not a PNG file: first chunk is not IHDR")
            width, height = struct.unpack(">II", handle.read(8))
            return "PNG", width, height
        if head == JPEG_SIGNATURE[:2]:
            handle.read(2)
            while True:
                marker = handle.read(2)
                if len(marker) < 2 or marker[0] != 0xFF:
                    raise ValueError("not a JPEG file: bad marker")
                code = marker[1]
                if code in (0xC0, 0xC1, 0xC2):  # SOF0/1/2: dimensions live here
                    # Segment layout: 2-byte length, 1-byte precision,
                    # then height and width as 2-byte big-endian values.
                    handle.read(2)  # segment length, not part of the data
                    handle.read(1)  # sample precision
                    height, width = struct.unpack(">HH", handle.read(4))
                    return "JPEG", width, height
                if code in (0xD8, 0xD9) or 0xD0 <= code <= 0xD7:
                    continue  # standalone markers, no length field
                (seg_len,) = struct.unpack(">H", handle.read(2))
                handle.seek(seg_len - 2, os.SEEK_CUR)
        raise ValueError("not a PNG or JPEG file: unknown signature")


def main():
    source = repo_path(SOURCE_NAME)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    # Never remove the output directory: the grader mounts it, so only
    # create it if missing and overwrite the file inside it.
    os.makedirs(out_dir, exist_ok=True)
    target = os.path.join(out_dir, OUTPUT_NAME)

    fmt, width, height = image_dimensions(source)
    size = os.path.getsize(source)

    # Gate self-check before writing anything.
    problems = []
    if width > MAX_SIDE or height > MAX_SIDE:
        problems.append(f"image is {width}x{height}, over the 1024x1024 cap")
    if size > MAX_BYTES:
        problems.append(f"image is {size} bytes, over the 1 MiB cap")
    if problems:
        for problem in problems:
            print(f"GATE FAIL: {problem}", file=sys.stderr)
        return 1

    shutil.copyfile(source, target)

    # Post-copy verification: read the output file back and compare its
    # bytes with the source, not just its size. A truncated or corrupted
    # copy must fail loudly instead of passing the gate silently.
    with open(source, "rb") as handle:
        source_bytes = handle.read()
    with open(target, "rb") as handle:
        output_bytes = handle.read()
    if output_bytes != source_bytes:
        print(
            f"VERIFY FAIL: {target} differs from {source} "
            f"({len(output_bytes)} bytes vs {len(source_bytes)} bytes)",
            file=sys.stderr,
        )
        return 1

    print(
        f"wrote {target}: {fmt} {width}x{height}, {size} bytes (gate: ok); "
        f"verified output bytes identical to source ({len(output_bytes)} bytes)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
