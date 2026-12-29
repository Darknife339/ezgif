from __future__ import annotations

import json
from collections.abc import Mapping
from importlib import resources
from typing import Any

from ._http import (
    build_url,
    extract_between,
    form_pairs,
    get,
    last_segment_id,
    normalize_fields,
    post,
    response_url,
    to_bytes,
)
from .errors import EzgifError


def _load_renderers() -> dict[str, str]:
    path = resources.files("ezgif").joinpath("data", "renderers.json")
    return json.loads(path.read_text(encoding="utf-8"))


_RENDERERS = _load_renderers()


def render(fields: Mapping[str, Any] | None = None, **kwargs: Any) -> str:
    """Create an animated GIF/WebP/APNG/AVIF from a list of images.

    ``files`` is a list of mappings with ``data`` (bytes), ``name`` and an
    optional per-frame ``delay`` (in milliseconds).
    """
    data = normalize_fields(fields, **kwargs)
    render_type = data.get("type")
    url = _RENDERERS.get(render_type)
    if not url:
        raise EzgifError(f'Invalid rendering type "{render_type}"')

    merged: dict[str, Any] = {
        "delay": 20,
        "dfrom": 1,
        "dto": 5,
        "fader-delay": 6,
        "fader-frames": 10,
        "loop": 0,
        "delays[]": [],
        "files[]": [],
        "nostack": "on",
    }
    merged.update(data)

    files = merged.get("files")
    if not isinstance(files, (list, tuple)):
        raise EzgifError("`files` list is required.")

    delays = list(merged.get("delays[]") or [])
    existing_files = list(merged.get("files[]") or [])

    parts: list[tuple[str, tuple[Any, Any]]] = []
    for index, item in enumerate(files):
        if not isinstance(item, Mapping):
            raise EzgifError(f"File buffer not provided for files[{index}]")
        if item.get("data") is None:
            raise EzgifError(f"File buffer not provided for files[{index}]")
        if not item.get("name"):
            raise EzgifError(f"File name not provided for files[{index}]")
        parts.append(
            ("files[]", (str(item["name"]), to_bytes(item["data"])))
        )
        frame_delay = item.get("delay")
        if frame_delay is None:
            frame_delay = merged["delay"]
        delays.append(frame_delay)

    merged["delays[]"] = delays
    merged["files[]"] = existing_files
    merged.pop("type", None)
    merged.pop("files", None)

    # Only the files and these two upload controls are sent in the first
    # multipart request; the remaining options go to the AJAX endpoint.
    parts.append(("msort", (None, "1")))
    parts.append(("upload", (None, "Upload and make a GIF!")))

    link = post(url, files=parts)
    redir = response_url(link)

    page = get(redir)
    merged["file"] = last_segment_id(redir)

    for chunk in page.text.split('value="'):
        if '"files[]"' in chunk:
            merged["files[]"].append(
                chunk.split('" name="files[]"')[0]
            )

    image = post(f"{redir}?ajax=true", data=form_pairs(merged))

    part = extract_between(
        image.text, '"outfile"><img src="', '" style="'
    )
    return build_url(part)
