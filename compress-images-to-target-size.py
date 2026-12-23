"""Find the best WebP quality that fits under a size limit in KB."""
from common import build_parser, encode_webp, find_images, load_image, output_path, process_each, report


def best_under_limit(image, limit_bytes: float):
    """Binary search over quality. Returns None if nothing fits."""
    low, high, best = 1, 100, None
    while low <= high:
        quality = (low + high) // 2
        data = encode_webp(image, quality)
        if len(data) <= limit_bytes:
            best, low = data, quality + 1
        else:
            high = quality - 1
    return best


def main() -> None:
    parser = build_parser(__doc__)
    parser.add_argument("-k", "--max-kb", type=float, default=150, help="size limit (default: 150)")
    args = parser.parse_args()

    def compress(source):
        data = best_under_limit(load_image(source), args.max_kb * 1024)
        if data is None:
            raise ValueError(f"cannot fit in {args.max_kb:g} KB, try resizing first")
        target = output_path(args.output, source)
        target.write_bytes(data)
        report(source, target)

    process_each(find_images(args.input), compress)


if __name__ == "__main__":
    main()
