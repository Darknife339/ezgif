from __future__ import annotations

import re

IMG_SRC_RE = re.compile(r'<img src="([^"]+)"')
FILE_SIZE_RE = re.compile(r"File size: <strong>([^<]+)</strong>")
PERCENT_RE = re.compile(r"\((<span[^>]*>.*?</span>)\)")
TAG_RE = re.compile(r"<[^>]+>")


def parse_result_html(html: str) -> dict[str, str | None]:
    """Parse the result URL, file size and optional percentage from HTML."""
    url_match = IMG_SRC_RE.search(html)
    url = url_match.group(1) if url_match else None

    size_match = FILE_SIZE_RE.search(html)
    size = size_match.group(1) if size_match else None

    percent_match = PERCENT_RE.search(html)
    percent = (
        TAG_RE.sub("", percent_match.group(1)) if percent_match else None
    )

    img_url = ("https:" + url.replace("https:", "")) if url else None
    return {"img_url": img_url, "size": size, "percent": percent}
