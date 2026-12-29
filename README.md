# ezgif (Python)

An unofficial Python client for [ezgif.com](https://ezgif.com/). It can create
and convert GIF/APNG/WebP/AVIF files, overlay images and text, optimize files,
and remove backgrounds.

This package is a full Python port/rewrite of the JavaScript
[`ezgif-node`](https://github.com/LMeiraba/ezgif-node) project by
[Meiraba](https://github.com/LMeiraba).

## Installation

Install from [PyPI](https://pypi.org/project/ezgif/):

```bash
pip install ezgif
```

Or install from source:

```bash
pip install .
```

For development:

```bash
pip install -e ".[dev]"
```

The only runtime dependency is `requests` (Python 3.9+).

## Features

- `convert` — convert between formats (35+ conversion directions);
- `render` — build an animation from a set of images;
- `overlay` — overlay one image on top of another;
- `text_overlay` — add text to an image or animation;
- `optimize` — optimize GIF, PNG, JPG, WebP, and video files;
- `effects.remove_bg` — remove the background.

Every function accepts either a mapping of parameters or keyword arguments.
Files can be passed as `bytes` or as file-like objects.

## Examples

### Create an animation (`render`)

```python
from pathlib import Path

import ezgif

url = ezgif.render(
    type="gif",  # gif, apng, webp, or avif
    files=[
        {"data": Path("1.png").read_bytes(), "name": "1.png", "delay": 100},
        {"data": Path("2.png").read_bytes(), "name": "2.png"},
        {"data": Path("3.png").read_bytes(), "name": "3.png"},
    ],
    # delay=150,                # default delay, ms
    # nostack="on",
    # dfrom=1,
    # dto=5,
    # loop=0,
    # fader="on",
    # "keep-first": "on",
    # global_colormap="on",     # gif only
    # percentage=90,            # webp only
    # skipfirst="on",           # apng only
)
print(url)
```

### Convert (`convert`)

```python
import ezgif

print(ezgif.convert("list"))  # list of available conversion types

url = ezgif.convert(
    type="gif-png",
    url="https://i.imgur.com/jopn0xJ.gif",
    # or:
    # file=open("img.gif", "rb").read(),
    # filename="upload.gif",
)
print(url)
```

Supported conversion types are listed in
[`ezgif/data/conversion.json`](ezgif/data/conversion.json) and are also
available via `ezgif.convert("list")`:

```text
video-gif, gif-mp4, video-jpg, video-png, gif-png, gif-sprite,
sprite-imgage, sprite-img, bmp-jpg, bmp-png, bmp-gif, png-jpg, png-gif,
png-bmp, gif-jpg, svg-png, svg-jpg, apng-gif, apng-webp, apng-mp4,
mng-apng, video-apng, gif-apng, video-webp, gif-webp, jpg-webp,
png-webp, webp-gif, webp-jpg, webp-png, webp-mp4, video-avif,
gif-avif, apng-avif, webp-avif, jpg-avif, avif-gif, avif-jpg, avif-png
```

### Video to GIF (`video-gif`)

```python
from pathlib import Path

import ezgif

gif_url = ezgif.convert(
    type="video-gif",
    file=Path("video.mp4").read_bytes(),
    filename="video.mp4",
    start=0,
    end=5,
    fps=10,
    size_type="width",
    size=800,
    method="ezgif-hybrid",
    quality=95,
    loop=0,
)
print(gif_url)
```

Available video-to-GIF encoder methods:

| Method | Description |
| --- | --- |
| `ezgif-hybrid` | Default hybrid encoder |
| `ezgif-hq` | High quality |
| `ezgif-tuned` | Adjustable quality |
| `ezgif-kmeans` | K-means |
| `ezgif` | Wu Quantizer + Floyd-Steinberg |
| `bayer` | Bayer dithering |
| `none` | No dithering (fast) |
| `sequence` | Output a sequence of GIF images instead of animating |

### Image overlay (`overlay`)

```python
from pathlib import Path

import ezgif

result = ezgif.overlay(
    file=Path("s.gif").read_bytes(),
    filename="s.gif",
    overlay={
        "file": Path("pic.png").read_bytes(),
        "filename": "over.png",
    },
    x=0,
    y=0,
    o_width=200,
    o_height=200,
)
print(result["img_url"], result["size"])
```

### Text overlay (`text_overlay`)

```python
from pathlib import Path

import ezgif

result = ezgif.text_overlay(
    file=Path("pic.png").read_bytes(),
    filename="pic.png",
    text="Hello World",
    size=50,
)
print(result["img_url"], result["txt_url"], result["size"])
```

`ezgif.textOverlay` is available as an alias for compatibility with the
original JavaScript package.

### Remove background (`effects.remove_bg`)

```python
import ezgif

url = ezgif.effects.remove_bg(
    url="https://media.lordicon.com/icons/wired/flat/298-coins.gif",
    tr_white="on",
    nostack="on",
)
print(url)
```

### Optimize (`optimize`)

```python
from pathlib import Path

import ezgif

result = ezgif.optimize(
    type="png",  # gif, gif-fix, png, jpg, webp, video
    file=Path("pic.png").read_bytes(),
    filename="img.png",
)
print(result)  # {"img_url": ..., "size": ..., "percent": ...}
```

## Error handling

All API errors are raised as `ezgif.EzgifError`:

```python
import ezgif

try:
    ezgif.convert(type="unknown", url="https://example.com/a.png")
except ezgif.EzgifError as exc:
    print(exc)
```

## Tests

```bash
pytest
```

## Credits

- Original JavaScript project:
  [`LMeiraba/ezgif-node`](https://github.com/LMeiraba/ezgif-node)
- This Python port is based on that project's API and behavior.
