from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from ._http import (
    form_pairs,
    last_segment_id,
    multipart_parts,
    normalize_fields,
    post,
    response_url,
    upload_parts,
)
from ._parsing import parse_result_html
from .errors import EzgifError

COLORS = [
    "White", "Black", "Yellow", "Red", "OrangeRed", "Orange", "Green",
    "Blue", "VioletRed1", "DeepPink", "orchid", "LimeGreen", "gold",
    "LightGray", "silver", "DarkGray",
]
BORDERS = [1, 2, 3, 4]
ALIGNS = ["center", "left", "right"]
FONTS = [
    "Impact", "Impact-Italic", "Roboto", "OpenSans-BoldItalic",
    "OpenSans-Regular", "OpenSans-Bold", "OpenSans-Italic", "NotoSans",
    "NotoSerif", "DidactGothic", "EBGaramond-Regular", "foo",
    "PoiretOne-Regular", "PT_Sans-Narrow-Web-Bold",
    "PT_Sans-Narrow-Web-Regular", "RuslanDisplay", "Jura-Regular",
    "Lobster-Regular", "MarckScript-Regular", "RussoOne-Regular", "Ubuntu-M",
    "Coiny-Regular", "ComicNeue-Regular", "ComicNeue-Bold",
    "GloriaHallelujah", "Shrikhand-Regular", "Amiri-Regular", "Amiri-Bold",
    "Amiri-BoldSlanted", "Arimo-Regular", "Arimo-Bold", "Arimo-BoldItalic",
    "Kanit-Regular", "Kanit-Bold", "Kanit-BoldItalic", "Catamaran-Regular",
    "Catamaran-Bold", "Mallanna-Regular", "Mandali-Regular", "Timmana-Regular",
    "Hind-Regular", "Hind-Bold", "NotoSansGeorgian-Bold",
    "NotoSansGeorgian-Regular", "NotoSerifGeorgian-Bold",
    "NotoSerifGeorgian-Regular", "UnDotum", "BM-Yeon-Sung",
    "HiMelody-Regular", "NotoSansKR-Regular", "NotoSansKR-Bold",
    "NotoSansKR-Light", "ZCOOLQingKeHuangYou-Regular",
    "ZCOOLXiaoWei-Regular",
]


def text_overlay(
    params: Mapping[str, Any] | None = None, **kwargs: Any
) -> dict[str, Any]:
    """Add text to an image or animation."""
    data = normalize_fields(params, **kwargs)

    upload = upload_parts(data)
    link = post("https://ezgif.com/add-text", files=upload)
    redir = response_url(link)
    file_id = last_segment_id(redir)

    fields: dict[str, Any] = {
        "fnum": 1,
        "size": 100,
        "font": "Impact",
        "align": "center",
        "color": "White",
        "border": 4,
        "op": 100,
        "left": 0,
        "top": 0,
        "dragged": 0,
    }
    fields.update(data)
    fields["file"] = file_id
    fields.pop("url", None)
    fields.pop("filename", None)

    txt_response = post(redir, data=form_pairs(fields))
    try:
        txt_payload = txt_response.json()
        image_html = txt_payload["image"]
        src_match = re.search(r'<img[^>]+src="([^"]+)"', image_html)
        if not src_match:
            raise ValueError("image tag not found")
        src_part = src_match.group(1)
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise EzgifError(
            "Something unknown happened here... please report to the creater"
        ) from exc

    txt_url = "https:" + src_part
    if "tmp/" not in txt_url:
        raise EzgifError(
            "Something unknown happened here... please report to the creater"
        )
    tmp_file = txt_url.split("tmp/", 1)[1]

    form_img = {
        "file": file_id,
        "f1[frame]": 1,
        "f1[left]": fields.get("left"),
        "f1[top]": fields.get("top"),
        "f1[dragged]": fields.get("dragged"),
        "f1[file]": tmp_file,
        "f1[text]": fields.get("text"),
        "f1[size]": fields.get("size"),
        "f1[from]": 1,
        "f1[to]": "end",
        "f1[font]": fields.get("font"),
        "f1[align]": fields.get("align"),
        "f1[border]": fields.get("border"),
        "f1[color]": fields.get("color"),
        "f1[op]": fields.get("op"),
        "ajax": "true",
    }
    image = post(
        f"{redir}?ajax=true", files=multipart_parts(form_img)
    )

    result = parse_result_html(image.text)
    if not result["img_url"]:
        raise EzgifError(
            "Something unknown happened here... please report to the creater"
        )
    return {
        "img_url": result["img_url"],
        "txt_url": txt_url,
        "size": result["size"],
    }
