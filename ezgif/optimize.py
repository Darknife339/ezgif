from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ._http import (
    last_segment_id,
    multipart_parts,
    normalize_fields,
    post,
    response_url,
    upload_parts,
)
from ._parsing import parse_result_html
from .errors import EzgifError

_TYPES = {
    "gif": "https://ezgif.com/optimize",
    "gif-fix": "https://ezgif.com/repair",
    "png": "https://ezgif.com/optipng",
    "jpg": "https://ezgif.com/jpegtran",
    "webp": "https://ezgif.com/optiwebp",
    "video": "https://ezgif.com/video-compressor",
}


def optimize(
    params: Mapping[str, Any] | None = None, **kwargs: Any
) -> dict[str, Any]:
    """Optimize a GIF, PNG, JPG, WebP or video.

    ``type`` selects the optimizer (``gif`` is used when omitted). Extra
    keyword arguments are sent as optimizer-specific form parameters.
    """
    data = normalize_fields(params, **kwargs)
    upload = upload_parts(data)
    url = _TYPES.get(data.get("type"), _TYPES["gif"])

    link = post(url, files=upload)
    redir = response_url(link)
    file_id = last_segment_id(redir)

    remaining = {
        key: value
        for key, value in data.items()
        if key not in ("file", "filename", "url", "type")
    }
    parts = [("file", (None, file_id))]
    parts.extend(multipart_parts(remaining))
    parts.append(("ajax", (None, "true")))

    image = post(f"{redir}?ajax=true", files=parts)

    result = parse_result_html(image.text)
    if not result["img_url"]:
        raise EzgifError(
            "Something unknown happened here... please report to the creater"
        )
    return {
        "img_url": result["img_url"],
        "size": result["size"],
        "percent": result["percent"],
    }
