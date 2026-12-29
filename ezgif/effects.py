from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ._http import (
    build_url,
    extract_between,
    last_segment_id,
    multipart_parts,
    normalize_fields,
    post,
    response_url,
    upload_parts,
)


def remove_bg(
    fields: Mapping[str, Any] | None = None, **kwargs: Any
) -> str:
    """Remove the background from a GIF/APNG/image or remote URL."""
    data = normalize_fields(fields, **kwargs)

    upload = upload_parts(data)
    link = post("https://ezgif.com/remove-background", files=upload)
    redir = response_url(link)
    file_id = last_segment_id(redir)

    remaining = {
        key: value
        for key, value in data.items()
        if key not in ("file", "filename", "url")
    }
    parts = [("file", (None, file_id))]
    parts.extend(multipart_parts(remaining))

    result = post(
        f"https://ezgif.com/effects/{file_id}?ajax=true", files=parts
    )

    part = extract_between(
        result.text, '<img src="//', '" style="width:'
    )
    return build_url(part, prefix="https://")
