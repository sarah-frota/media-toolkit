"""Convert animated GIFs to animated WebP, keeping timing and loop count."""
from PIL import Image, ImageSequence

from common import build_parser, find_images, output_path, process_each, report


def main() -> None:
    parser = build_parser(__doc__)
    parser.add_argument("-q", "--quality", type=int, default=80)
    args = parser.parse_args()

    def convert(source):
        with Image.open(source) as gif:
            loop = gif.info.get("loop", 1)
            frames, durations = [], []
            for frame in ImageSequence.Iterator(gif):
                frames.append(frame.convert("RGBA"))
                durations.append(frame.info.get("duration", 100))
        target = output_path(args.output, source)
        frames[0].save(target, "WEBP", save_all=True, append_images=frames[1:],
                       duration=durations, loop=loop, quality=args.quality, method=6)
        report(source, target)

    process_each(find_images(args.input, {".gif"}), convert)


if __name__ == "__main__":
    main()
