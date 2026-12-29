from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

import requests

from .errors import EzgifError

DEFAULT_TIMEOUT = 120

# A browser-like User-Agent helps avoid bot protection on ezgif.com.
DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/136.0.0.0 Safari/537.36"
    )
}

RETRY_MESSAGE = "Try again. If it continues, report to the creater."
UNKNOWN_ERROR = "Opse something unknown happened! :("
UNKNOWN_RESULT_ERROR = (
    "Something unknown happened here... please report to the creater"
)
FILENAME_ERROR = "filename must be provided to upload files.(with extention)"


def normalize_fields(
    fields: Mapping[str, Any] | None = None, **kwargs: Any
) -> dict[str, Any]:
    """Return a shallow copy of a fields mapping merged with keyword arguments."""
    if fields is None:
        result: dict[str, Any] = {}
    elif isinstance(fields, Mapping):
        result = dict(fields)
    else:
        raise TypeError("fields must be a mapping")
    result.update(kwargs)
    return result


def _http_error(response: requests.Response) -> EzgifError:
    data = response.text
    if not data:
        data = RETRY_MESSAGE
    return EzgifError(
        json.dumps(
            {"statusCode": response.status_code, "data": data},
            indent=4,
            ensure_ascii=False,
        )
    )


def _request(method: str, url: str, **kwargs: Any) -> requests.Response:
    timeout = kwargs.pop("timeout", DEFAULT_TIMEOUT)
    headers = dict(DEFAULT_HEADERS)
    headers.update(kwargs.pop("headers", None) or {})

    try:
        response = requests.request(
            method, url, headers=headers, timeout=timeout, **kwargs
        )
    except requests.RequestException as exc:
        raise EzgifError(UNKNOWN_ERROR) from exc

    if response.status_code >= 400:
        raise _http_error(response)
    return response


def post(url: str, **kwargs: Any) -> requests.Response:
    return _request("POST", url, **kwargs)


def get(url: str, **kwargs: Any) -> requests.Response:
    return _request("GET", url, **kwargs)


def to_bytes(data: Any) -> bytes:
    if isinstance(data, bytes):
        return data
    if isinstance(data, (bytearray, memoryview)):
        return bytes(data)
    if isinstance(data, str):
        return data.encode("utf-8")
    if hasattr(data, "read"):
        return data.read()
    return bytes(data)


def stringify(value: Any) -> str:
    """Serialize a value the way JavaScript form encoding would."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return ""
    return str(value)


def upload_parts(
    fields: Mapping[str, Any],
    *,
    content_field: str = "new-image",
    url_field: str = "new-image-url",
) -> list[tuple[str, tuple[Any, Any]]]:
    """Build multipart parts for uploading either a file or a remote URL."""
    file = fields.get("file")
    if file is not None:
        filename = fields.get("filename")
        if not filename:
            raise EzgifError(FILENAME_ERROR)
        return [(content_field, (str(filename), to_bytes(file)))]

    url = fields.get("url")
    if url:
        return [(url_field, (None, stringify(url)))]

    raise EzgifError("Either file or url field is required.")


def multipart_parts(
    fields: Mapping[str, Any], *, exclude: tuple[str, ...] = ()
) -> list[tuple[str, tuple[None, str]]]:
    """Convert fields into multipart/form-data parts (without file uploads).

    Passing these parts through ``requests``' ``files=`` argument forces a
    multipart body even when no actual file is attached, which ezgif expects
    for most of its AJAX endpoints.
    """
    parts: list[tuple[str, tuple[None, str]]] = []
    for key, value in fields.items():
        if key in exclude:
            continue
        if isinstance(value, (list, tuple)):
            for item in value:
                parts.append((key, (None, stringify(item))))
        else:
            parts.append((key, (None, stringify(value))))
    return parts


def form_pairs(fields: Mapping[str, Any]) -> list[tuple[str, str]]:
    """Encode fields for application/x-www-form-urlencoded requests."""
    pairs: list[tuple[str, str]] = []
    for key, value in fields.items():
        if isinstance(value, (list, tuple)):
            for item in value:
                pairs.append((key, stringify(item)))
        else:
            pairs.append((key, stringify(value)))
    return pairs


def response_url(response: requests.Response) -> str:
    url = response.url
    if not url:
        raise EzgifError("opse! something unknown happened!")
    return url


def last_segment_id(url: str) -> str:
    return url.split("/")[-1].replace(".html", "")


def extract_between(text: str, start: str, end: str) -> str | None:
    """Mimic ``text.split(start)[1].split(end)[0]`` safely.

    If the expected closing marker is missing (ezgif occasionally changes its
    markup), fall back to the end of the quoted attribute value.
    """
    if start not in text:
        return None
    part = text.split(start, 1)[1]
    # Most markers point at the beginning of an HTML attribute value
    # (src=", href=", ...). The value always ends at the next quote.
    if start.endswith('="') and '"' in part:
        return part.split('"', 1)[0]
    if end in part:
        return part.split(end, 1)[0]
    if '"' in part:
        return part.split('"', 1)[0]
    return part


def build_url(part: str | None, prefix: str = "https:") -> str:
    """Build an absolute CDN URL from a value extracted out of the HTML."""
    if part is None:
        part = "undefined"
    url = prefix + part.replace("https:", "")
    if "undefined" in url:
        raise EzgifError(UNKNOWN_RESULT_ERROR)
    return url
