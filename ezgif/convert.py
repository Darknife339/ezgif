from __future__ import annotations

import json
from importlib import resources
from typing import Any

from ._http import (
    build_url,
    extract_between,
    form_pairs,
    last_segment_id,
    normalize_fields,
    post,
    response_url,
    upload_parts,
)
from .errors import EzgifError


def _load_conversions() -> dict[str, dict[str, Any]]:
    path = resources.files("ezgif").joinpath("data", "conversion.json")
    return json.loads(path.read_text(encoding="utf-8"))


_CONVERSIONS = _load_conversions()


def convert(
    fields: dict[str, Any] | str | None = None, **kwargs: Any
) -> list[str] | str:
    """Convert a file or remote URL from one format to another.

    Call ``convert("list")`` to get all supported conversion types.
    """
    if isinstance(fields, str):
        if fields.lower() == "list":
            return list(_CONVERSIONS)
        raise EzgifError(f'Invalid conversion type "{fields}"')

    data = normalize_fields(fields, **kwargs)
    conversion_type = data.get("type")
    spec = _CONVERSIONS.get(conversion_type)
    if not spec:
        raise EzgifError(f'Invalid conversion type "{conversion_type}"')

    # The original implementation uploads the file before validating extra
    # parameters. Keep the same request order for behavioural compatibility.
    upload = upload_parts(data)
    link = post(spec["url"], files=upload)
    redir = response_url(link)
    file_id = last_segment_id(redir)

    remaining = {
        key: value
        for key, value in data.items()
        if key not in ("type", "file", "filename", "url")
    }
    provided = set(remaining)

    for required in spec.get("req_params", []):
        if required not in provided:
            raise EzgifError(f'"{required}" is a required param.')

    either_params = spec.get("either_params", [])
    if either_params and not any(param in provided for param in either_params):
        raise EzgifError(
            "Either one these params has to be provided, "
            + ", ".join(either_params)
        )

    params = dict(spec.get("params", {}))
    params["file"] = file_id
    params.update(remaining)

    image = post(f"{redir}?ajax=true", data=form_pairs(params))

    split = spec["split"]
    part = extract_between(image.text, split["start"], split["end"])
    return build_url(part)
