"""Create several widths of each image and print a ready-to-paste <img srcset>."""
from html import escape
from urllib.parse import quote

from PIL import Image

from common import build_parser, encode_webp, find_images, load_image, output_path, process_each, report


def main() -> None:
    parser = build_parser(__doc__)
    parser.add_argument("-w", "--widths", type=int, nargs="+", default=[480, 768, 1200, 1920])
    parser.add_argument("-q", "--quality", type=int, default=82)
    args = parser.parse_args()

    def generate(source):
        image = load_image(source)
        # never upscale: cap every requested width at the original width
        widths = sorted({min(width, image.width) for width in args.widths})
        entries = []
        for width in widths:
            height = max(1, round(image.height * width / image.width))
            resized = image.resize((width, height), Image.LANCZOS)
            target = output_path(args.output, source, f"-{width}w")
            target.write_bytes(encode_webp(resized, args.quality))
            report(source, target)
            entries.append((quote(target.name), width, height))
        name, width, height = entries[-1]
        srcset = ", ".join(f"{n} {w}w" for n, w, _ in entries)
        print(f'\n<img src="{name}" srcset="{srcset}" sizes="100vw"\n'
              f'     width="{width}" height="{height}" alt="{escape(source.stem)}" loading="lazy">\n')

    process_each(find_images(args.input), generate)


if __name__ == "__main__":
    main()
