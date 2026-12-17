#!/usr/bin/env python3
"""Proud Little Baker — entry point for the robot-bread image bounty.

The artwork itself (a flour-dusted kitchen robot proudly holding a
hilariously lopsided sourdough loaf overhead) was drawn procedurally
ahead of time and is shipped in this repository as ``assets/entry.png``.

This script deliberately uses only the Python standard library.  The
grading environment provides no third-party imaging library, so
depending on one here would make the run fail before any image could
be produced.  Instead, this entry point:

1. locates the pre-rendered ``assets/entry.png`` next to this file,
2. verifies it really is a 1024x1024 PNG no larger than 1 MiB
   (signature, chunk structure, CRCs, IHDR dimensions, IDAT/IEND),
3. copies it atomically to ``/output/entry.png``, and
4. verifies the copy byte-for-byte against the source.

No third-party package is imported, so the script runs unchanged in a
bare ``python3 -P -s`` interpreter.
"""

import binascii
import hashlib
import os
import struct
import sys
import tempfile

EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
MAX_BYTES = 1024 * 1024  # 1 MiB hard limit for the entry image
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
DEFAULT_OUTPUT = "/output/entry.png"
ASSET_RELATIVE = os.path.join("assets", "entry.png")


class EntryError(RuntimeError):
    """Raised when the bundled artwork fails verification."""


def asset_candidates():
    """Yield the places the bundled artwork may live, best first.

    The primary location is ``assets/entry.png`` beside this script,
    which is how the repository is laid out.  The current-working-
    directory variant is a fallback for runners that copy the tree and
    execute from inside it without preserving ``__file__`` semantics.
    An explicit ``ENTRY_ASSET`` environment override wins over both,
    which is handy for local testing.
    """
    override = os.environ.get("ENTRY_ASSET")
    if override:
        yield override
    script_dir = os.path.dirname(os.path.abspath(__file__))
    yield os.path.join(script_dir, ASSET_RELATIVE)
    yield os.path.join(os.getcwd(), ASSET_RELATIVE)


def find_asset():
    """Return the first existing artwork path, or raise EntryError."""
    tried = []
    for candidate in asset_candidates():
        tried.append(candidate)
        if os.path.isfile(candidate):
            return candidate
    raise EntryError(
        "bundled artwork not found; tried: " + ", ".join(tried)
    )


def verify_png_bytes(data, label):
    """Verify raw PNG bytes and return an info dict.

    Checks, in order: non-empty and within the size budget, the PNG
    signature, a well-formed chunk walk where every chunk CRC matches,
    IHDR as the first chunk carrying exactly the expected dimensions,
    at least one IDAT chunk, and IEND as the final chunk ending
    exactly at end-of-file (no trailing garbage).
    """
    size = len(data)
    if size == 0:
        raise EntryError("%s is empty" % label)
    if size > MAX_BYTES:
        raise EntryError(
            "%s is %d bytes, over the %d-byte limit" % (label, size, MAX_BYTES)
        )
    if not data.startswith(PNG_SIGNATURE):
        raise EntryError("%s does not start with the PNG signature" % label)

    offset = len(PNG_SIGNATURE)
    width = height = None
    bit_depth = color_type = None
    saw_idat = False
    saw_iend = False
    chunk_index = 0

    while offset < size:
        if offset + 8 > size:
            raise EntryError("%s has a truncated chunk header" % label)
        (length,) = struct.unpack(">I", data[offset:offset + 4])
        chunk_type = data[offset + 4:offset + 8]
        data_start = offset + 8
        data_end = data_start + length
        crc_end = data_end + 4
        if crc_end > size:
            raise EntryError(
                "%s has a truncated %r chunk" % (label, chunk_type)
            )
        chunk_data = data[data_start:data_end]
        (stored_crc,) = struct.unpack(">I", data[data_end:crc_end])
        actual_crc = binascii.crc32(chunk_type + chunk_data) & 0xFFFFFFFF
        if actual_crc != stored_crc:
            raise EntryError(
                "%s has a bad CRC in chunk %r" % (label, chunk_type)
            )

        if chunk_index == 0 and chunk_type != b"IHDR":
            raise EntryError("%s first chunk is not IHDR" % label)
        if chunk_type == b"IHDR":
            if length != 13:
                raise EntryError("%s IHDR length is %d, expected 13"
                                 % (label, length))
            width, height = struct.unpack(">II", chunk_data[0:8])
            bit_depth = chunk_data[8]
            color_type = chunk_data[9]
        elif chunk_type == b"IDAT":
            saw_idat = True
        elif chunk_type == b"IEND":
            saw_iend = True
            if crc_end != size:
                raise EntryError("%s has trailing bytes after IEND" % label)

        offset = crc_end
        chunk_index += 1

    if width is None or height is None:
        raise EntryError("%s has no IHDR dimensions" % label)
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        raise EntryError(
            "%s is %dx%d, expected %dx%d"
            % (label, width, height, EXPECTED_WIDTH, EXPECTED_HEIGHT)
        )
    if not saw_idat:
        raise EntryError("%s has no IDAT chunk" % label)
    if not saw_iend:
        raise EntryError("%s has no IEND chunk" % label)

    return {
        "width": width,
        "height": height,
        "bit_depth": bit_depth,
        "color_type": color_type,
        "size": size,
        "sha256": hashlib.sha256(data).hexdigest(),
    }


def validate_pixel_stream(data, info, label):
    """Decompress the IDAT stream and check the raw scanlines.

    Structural checks alone would accept a PNG whose compressed pixel
    data is corrupt.  Using only ``zlib`` from the standard library,
    this inflates the concatenated IDAT payload and confirms it holds
    exactly one filter byte plus one row of pixels per image row, with
    every filter byte in the legal 0-4 range.  Only the plain,
    non-interlaced 8-bit layout the bundled artwork uses is accepted;
    anything else is reported rather than silently passed through.
    """
    import zlib

    channels_by_color_type = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
    color_type = info["color_type"]
    if color_type not in channels_by_color_type:
        raise EntryError(
            "%s has unsupported PNG color type %r" % (label, color_type)
        )
    if info["bit_depth"] != 8:
        raise EntryError(
            "%s has bit depth %r, expected 8" % (label, info["bit_depth"])
        )

    # Re-walk the chunks to gather the IDAT payload and confirm the
    # image is not interlaced (Adam7 would change the row layout).
    idat_parts = []
    offset = len(PNG_SIGNATURE)
    while offset + 8 <= len(data):
        (length,) = struct.unpack(">I", data[offset:offset + 4])
        chunk_type = data[offset + 4:offset + 8]
        chunk_data = data[offset + 8:offset + 8 + length]
        if chunk_type == b"IHDR" and chunk_data[12] != 0:
            raise EntryError("%s is interlaced; expected plain rows" % label)
        if chunk_type == b"IDAT":
            idat_parts.append(chunk_data)
        offset += 12 + length

    try:
        raw = zlib.decompress(b"".join(idat_parts))
    except zlib.error as exc:
        raise EntryError("%s IDAT stream does not inflate: %s" % (label, exc))

    channels = channels_by_color_type[color_type]
    row_bytes = 1 + info["width"] * channels  # filter byte + pixels
    expected = row_bytes * info["height"]
    if len(raw) != expected:
        raise EntryError(
            "%s inflated to %d bytes, expected %d (%d rows of %d)"
            % (label, len(raw), expected, info["height"], row_bytes)
        )
    for row in range(info["height"]):
        filter_byte = raw[row * row_bytes]
        if filter_byte > 4:
            raise EntryError(
                "%s row %d has illegal PNG filter byte %d"
                % (label, row, filter_byte)
            )
    return len(raw)


def read_and_verify(path, label):
    """Read a file fully and verify it as the entry PNG.

    Both layers run on every read: the structural chunk/CRC/dimension
    verification and the pixel-stream inflation check, so the source
    artwork and the written copy are held to exactly the same bar.
    """
    with open(path, "rb") as handle:
        data = handle.read()
    info = verify_png_bytes(data, label)
    info["raw_bytes"] = validate_pixel_stream(data, info, label)
    return data, info


def copy_atomically(data, destination):
    """Write ``data`` to ``destination`` via a same-directory temp file.

    Writing to a temporary file in the destination directory and then
    ``os.replace``-ing it means a reader never observes a half-written
    entry image, and a failed run never clobbers a good previous copy.
    """
    dest_dir = os.path.dirname(os.path.abspath(destination))
    os.makedirs(dest_dir, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(
        prefix=".entry-", suffix=".tmp", dir=dest_dir
    )
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, destination)
    except BaseException:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise


def main():
    source = find_asset()
    data, source_info = read_and_verify(source, "source artwork")

    destination = os.environ.get("ENTRY_OUT", DEFAULT_OUTPUT)
    try:
        copy_atomically(data, destination)
    except OSError as exc:
        if destination != DEFAULT_OUTPUT:
            raise
        # The grading contract is /output/entry.png; only if that
        # directory is genuinely unwritable do we fall back to a
        # local entry.png so the artwork is still produced somewhere.
        fallback = os.path.join(os.getcwd(), "entry.png")
        print(
            "warning: cannot write %s (%s); falling back to %s"
            % (destination, exc, fallback),
            file=sys.stderr,
        )
        destination = fallback
        copy_atomically(data, destination)

    _, dest_info = read_and_verify(destination, "written entry")
    if dest_info["sha256"] != source_info["sha256"]:
        raise EntryError("written entry does not match the source artwork")

    print(
        "entry.png: %dx%d, %d bytes, sha256 %s -> %s"
        % (
            dest_info["width"],
            dest_info["height"],
            dest_info["size"],
            dest_info["sha256"],
            destination,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
