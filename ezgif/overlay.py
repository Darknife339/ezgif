from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ._http import (
    last_segment_id,
    multipart_parts,
    normalize_fields,
    post,
    response_url,
    to_bytes,
)
from ._parsing import parse_result_html
from .errors import EzgifError


def overlay(fields: Mapping[str, Any] | None = None, **kwargs: Any) -> dict[str, Any]:
    """Overlay one image on top of another image or animation."""
    data = normalize_fields(fields, **kwargs)

    file = data.get("file")
    filename = data.get("filename")
    if file is None or not filename:
        raise EzgifError(
            "filename must be provided to upload files.(with extention)"
        )
    overlay_file = data.get("overlay")
    if not isinstance(overlay_file, Mapping) or overlay_file.get("file") is None:
        raise EzgifError("`overlay` with a file and filename is required.")
    if not overlay_file.get("filename"):
        raise EzgifError(
            "filename must be provided to upload files.(with extention)"
        )

    link = post(
        "https://ezgif.com/overlay",
        files=[("new-image", (str(filename), to_bytes(file)))],
    )
    redir = response_url(link)
    file_id = last_segment_id(redir)

    link_over = post(
        redir,
        files=[
            (
                "new-overlay",
                (
                    str(overlay_file["filename"]),
                    to_bytes(overlay_file["file"]),
                ),
            ),
            ("overlay", (None, "Upload image!")),
        ],
    )
    redir_over = response_url(link_over)
    overlay_id = last_segment_id(redir_over)

    form = {
        "file": file_id,
        "overlay-file": overlay_id,
        "posX": data.get("x") or 0,
        "posY": data.get("y") or 0,
        "ow": data.get("o_width") or 400,
        "oh": data.get("o_height") or 400,
        "ajax": "true",
    }
    image = post(
        f"{redir_over}?ajax=true", files=multipart_parts(form)
    )

    result = parse_result_html(image.text)
    if not result["img_url"]:
        raise EzgifError(
            "Something unknown happened here... please report to the creater"
        )
    return {"img_url": result["img_url"], "size": result["size"]}
