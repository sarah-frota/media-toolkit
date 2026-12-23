"""Convert JPG, PNG, BMP and TIFF images to WebP."""
from common import build_parser, encode_webp, find_images, load_image, output_path, process_each, report


def main() -> None:
    parser = build_parser(__doc__)
    parser.add_argument("-q", "--quality", type=int, default=82, help="1-100 (default: 82)")
    parser.add_argument("--lossless", action="store_true", help="keep every pixel")
    args = parser.parse_args()

    def convert(source):
        data = encode_webp(load_image(source), args.quality, args.lossless)
        target = output_path(args.output, source)
        target.write_bytes(data)
        report(source, target)

    process_each(find_images(args.input), convert)


if __name__ == "__main__":
    main()
