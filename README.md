# Media Toolkit

A practical Python toolkit for cleaning, converting, compressing, and resizing images, SVG files, and videos. It includes a graphical desktop interface plus focused command-line utilities for WebP workflows.

## Quick start — graphical interface

The main application is `media-toolkit.py`.

1. Install [Python 3.10 or later](https://www.python.org/downloads/).
2. Open this folder in Visual Studio Code.
3. In the VS Code terminal, install the dependency:

   ```bash
   python -m pip install -r requirements.txt
   ```

4. Run the application:

   ```bash
   python media-toolkit.py
   ```

5. Select the folder containing your files, choose the processing options, and start.

You can also open `media-toolkit.py` in VS Code and select **Run Python File**. On Windows, double-click `START.bat` after installing the requirements.

> The interface uses Tkinter, which is usually included with Python. On some Linux distributions, you may need to install `python3-tk` using your system package manager.

## Main application features

### Images
- Compress images or save them using lossless settings where supported.
- Set output quality.
- Target a maximum file size in KB for WebP output.
- Convert to WebP, JPEG, PNG, BMP, TIFF, or GIF.
- Keep the original format when supported.
- Resize by width and height, with an option to preserve the aspect ratio.
- Preserve GIF/WebP animation when exporting to GIF.
- Remove transparency by placing the image on a solid white background.

Supported input extensions include WebP, JPG/JPEG, PNG, BMP, TIFF, GIF, AVIF, HEIC, and HEIF. Actual support for some formats depends on the codecs available in the installed Pillow build.

### SVG files
- Remove metadata and editor-specific information from SVG files.

### Videos
- Remove metadata without re-encoding the video.
- Requires FFmpeg to be installed and available on your system PATH.

By default, processed files are saved to a new folder inside your `Downloads` directory. Original files are not overwritten.

## WebP command-line utilities

These focused scripts are also included for users who prefer terminal workflows:

| Script | Description |
| --- | --- |
| `convert-images-to-webp.py` | Convert static images to WebP, with lossy or lossless output |
| `compress-images-to-target-size.py` | Find the highest WebP quality that fits a target size in KB |
| `create-responsive-webp-srcset.py` | Generate multiple image widths and a ready-to-use `srcset` example |
| `convert-gif-to-animated-webp.py` | Convert animated GIF files to animated WebP |
| `remove-webp-metadata.py` | Remove WebP metadata without re-encoding |

Examples:

```bash
python convert-images-to-webp.py photos/ -q 80
python compress-images-to-target-size.py image.png --max-kb 120
python create-responsive-webp-srcset.py image.jpg --widths 480 960 1440
python convert-gif-to-animated-webp.py animation.gif
python remove-webp-metadata.py images/
```

Run any script with `--help` to see all available options. The command-line utilities process files directly inside the selected folder and do not recurse into subfolders.

## Project structure

```text
media-toolkit/
├── media-toolkit.py
├── START.bat
├── common.py
├── convert-images-to-webp.py
├── compress-images-to-target-size.py
├── create-responsive-webp-srcset.py
├── convert-gif-to-animated-webp.py
├── remove-webp-metadata.py
├── requirements.txt
├── README.md
├── LICENSE
└── .gitignore
```

## Requirements

- Python 3.10 or later.
- Pillow 10 or later.
- FFmpeg (optional; only required for video metadata cleaning in the graphical application).

## Support the project

If you find Media Toolkit useful, you can support its development by buying me a coffee.

<p align="center">
  <a href="https://buymeacoffee.com/sarahfrota" target="_blank">
    <img src="https://img.buymeacoffee.com/button-api/?text=Buy%20me%20a%20coffee&emoji=%E2%98%95&slug=sarahfrota&button_colour=FFDD00&font_colour=000000&font_family=Cookie&outline_colour=000000&coffee_colour=ffffff" alt="Buy me a coffee" height="41">
  </a>
</p>

## License

[MIT](LICENSE) — © Sarah Frota.
