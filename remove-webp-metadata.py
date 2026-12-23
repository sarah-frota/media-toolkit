"""Remove EXIF and XMP from WebP files without re-encoding (no quality loss).

Note: an EXIF rotation flag is removed as well.
"""
import struct

from common import build_parser, find_images, output_path, process_each, report


def strip_metadata(data: bytes) -> bytes:
    if data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        raise ValueError("not a valid WebP file")
    body, position = b"", 12
    while position + 8 <= len(data):
        kind, size = struct.unpack_from("<4sI", data, position)
        end = position + 8 + size + (size & 1)  # chunks are padded to even sizes
        chunk = bytearray(data[position:end])
        position = end
        if kind in (b"EXIF", b"XMP "):
            continue
        if kind == b"VP8X":
            chunk[8] &= 0xF3  # clear the EXIF and XMP flags
        body += bytes(chunk)
    return b"RIFF" + struct.pack("<I", len(body) + 4) + b"WEBP" + body


def main() -> None:
    args = build_parser(__doc__).parse_args()

    def clean(source):
        data = strip_metadata(source.read_bytes())
        target = output_path(args.output, source)
        target.write_bytes(data)
        report(source, target)

    process_each(find_images(args.input, {".webp"}), clean)


if __name__ == "__main__":
    main()
