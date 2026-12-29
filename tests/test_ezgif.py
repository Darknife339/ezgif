import json

import pytest
import requests

import ezgif
from ezgif import _http


class FakeResponse:
    def __init__(self, url, text="", status_code=200, json_data=None):
        self.url = url
        self.text = text
        self.status_code = status_code
        self._json_data = json_data

    def json(self):
        if self._json_data is not None:
            return self._json_data
        return json.loads(self.text)


@pytest.fixture
def mock_requests(monkeypatch):
    calls = []
    responses = []

    def fake_request(method, url, **kwargs):
        calls.append({"method": method, "url": url, **kwargs})
        response = responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response

    monkeypatch.setattr(_http.requests, "request", fake_request)
    return calls, responses


def _names(parts):
    return [part[0] for part in parts]


def test_convert_list_returns_all_types():
    types = ezgif.convert("list")
    assert isinstance(types, list)
    assert "gif-png" in types
    assert "video-gif" in types
    assert "avif-png" in types
    # A new list is returned on each call.
    assert types is not ezgif.convert("LIST")


def test_convert_url_success(mock_requests):
    calls, responses = mock_requests
    redir = "https://ezgif.com/gif-to-png/abc123.html"
    responses.extend(
        [
            FakeResponse(redir),
            FakeResponse(
                redir + "?ajax=true",
                text=(
                    '<a class="small button danger" href="//ezgif.com/tmp/out.zip">'
                    "Download frames as ZIP"
                ),
            ),
        ]
    )

    result = ezgif.convert(
        {"type": "gif-png", "url": "https://example.com/a.gif"}
    )

    assert result == "https://ezgif.com/tmp/out.zip"
    assert calls[0]["url"] == "https://ezgif.com/split"
    assert calls[0]["files"] == [
        ("new-image-url", (None, "https://example.com/a.gif"))
    ]
    assert calls[1]["url"] == redir + "?ajax=true"
    pairs = dict(calls[1]["data"])
    assert pairs["file"] == "abc123"
    assert pairs["method"] == "im"


def test_convert_video_gif_uses_current_encoder_defaults(mock_requests):
    calls, responses = mock_requests
    redir = "https://ezgif.com/video-to-gif/vid.html"
    responses.extend(
        [
            FakeResponse(redir),
            FakeResponse(
                redir + "?ajax=true",
                text='<img src="//ezgif.com/tmp/out.gif" width="10" height="10">',
            ),
        ]
    )

    result = ezgif.convert(type="video-gif", file=b"mp4", filename="clip.mp4")
    assert result == "https://ezgif.com/tmp/out.gif"
    pairs = dict(calls[1]["data"])
    assert pairs["method"] == "ezgif-hybrid"
    assert pairs["size_type"] == "width"
    assert pairs["size"] == "800"
    assert pairs["fps"] == "10"
    assert pairs["quality"] == "95"
    assert pairs["loop"] == "0"
    assert "ffmpeg" not in pairs.values()


def test_convert_video_gif_method_override(mock_requests):
    calls, responses = mock_requests
    redir = "https://ezgif.com/video-to-gif/vid.html"
    responses.extend(
        [
            FakeResponse(redir),
            FakeResponse(
                redir + "?ajax=true",
                text='<img src="//ezgif.com/tmp/out.gif" width="10" height="10">',
            ),
        ]
    )
    ezgif.convert(
        type="video-gif",
        file=b"mp4",
        filename="clip.mp4",
        method="bayer",
        fps=15,
    )
    pairs = dict(calls[1]["data"])
    assert pairs["method"] == "bayer"
    assert pairs["fps"] == "15"


def test_convert_file_success_and_kwargs(mock_requests):
    calls, responses = mock_requests
    redir = "https://ezgif.com/png-to-jpg/xyz.html"
    responses.extend(
        [
            FakeResponse(redir),
            FakeResponse(
                redir + "?ajax=true",
                text='<img src="//ezgif.com/tmp/out.jpg" style="width: 10px">',
            ),
        ]
    )

    result = ezgif.convert(
        type="png-jpg",
        file=b"png-bytes",
        filename="pic.png",
        background="#000000",
    )

    assert result == "https://ezgif.com/tmp/out.jpg"
    assert calls[0]["files"] == [("new-image", ("pic.png", b"png-bytes"))]
    pairs = dict(calls[1]["data"])
    assert pairs["file"] == "xyz"
    assert pairs["background"] == "#000000"
    assert pairs["percentage"] == "85"


def test_convert_accepts_str_and_bytes_filenames():
    with pytest.raises(ezgif.EzgifError, match="filename must be provided"):
        ezgif.convert(type="png-jpg", file=b"data")


def test_convert_invalid_type():
    with pytest.raises(ezgif.EzgifError, match='Invalid conversion type "nope"'):
        ezgif.convert(type="nope", url="https://example.com/a.png")
    with pytest.raises(ezgif.EzgifError, match='Invalid conversion type "nope"'):
        ezgif.convert("nope")


def test_convert_requires_file_or_url():
    with pytest.raises(ezgif.EzgifError, match="Either file or url"):
        ezgif.convert(type="gif-png")


def test_convert_validates_required_and_either_params(mock_requests):
    calls, responses = mock_requests
    responses.extend(
        [
            FakeResponse("https://ezgif.com/gif-to-sprite/a.html"),
            FakeResponse("https://ezgif.com/gif-to-sprite/b.html"),
        ]
    )

    with pytest.raises(ezgif.EzgifError, match='"format" is a required param'):
        ezgif.convert(type="gif-sprite", url="https://example.com/a.gif")

    # Second attempt: upload response plus the missing "either" parameter.
    with pytest.raises(ezgif.EzgifError, match="Either one these params"):
        ezgif.convert(
            type="gif-sprite",
            format="png",
            url="https://example.com/a.gif",
        )

    assert len(calls) == 2


def test_convert_http_error_and_network_error(mock_requests):
    calls, responses = mock_requests
    responses.append(FakeResponse("https://ezgif.com/x", text="boom", status_code=500))

    with pytest.raises(ezgif.EzgifError) as exc_info:
        ezgif.convert(type="gif-png", url="https://example.com/a.gif")
    payload = json.loads(str(exc_info.value))
    assert payload == {"statusCode": 500, "data": "boom"}

    responses.append(requests.ConnectionError("no network"))
    with pytest.raises(ezgif.EzgifError, match="unknown happened"):
        ezgif.convert(type="gif-png", url="https://example.com/a.gif")


def test_convert_http_error_empty_body(mock_requests):
    calls, responses = mock_requests
    responses.append(FakeResponse("https://ezgif.com/x", text="", status_code=502))

    with pytest.raises(ezgif.EzgifError) as exc_info:
        ezgif.convert(type="gif-png", url="https://example.com/a.gif")
    payload = json.loads(str(exc_info.value))
    assert payload["statusCode"] == 502
    assert "Try again" in payload["data"]


def test_convert_falls_back_when_closing_marker_is_missing(mock_requests):
    calls, responses = mock_requests
    redir = "https://ezgif.com/png-to-jpg/abc.html"
    responses.extend(
        [
            FakeResponse(redir),
            FakeResponse(
                redir + "?ajax=true",
                text='<img src="//s5.ezgif.com/tmp/out.jpg" width="1" height="1">',
            ),
        ]
    )

    result = ezgif.convert(type="png-jpg", url="https://example.com/a.png")
    assert result == "https://s5.ezgif.com/tmp/out.jpg"


def test_convert_missing_split_marker_raises(mock_requests):
    calls, responses = mock_requests
    redir = "https://ezgif.com/gif-to-png/abc.html"
    responses.extend(
        [
            FakeResponse(redir),
            FakeResponse(redir + "?ajax=true", text="<html>unexpected</html>"),
        ]
    )

    with pytest.raises(ezgif.EzgifError, match="Something unknown happened"):
        ezgif.convert(type="gif-png", url="https://example.com/a.gif")


def test_render_success(mock_requests):
    calls, responses = mock_requests
    redir = "https://ezgif.com/maker/render1.html"
    responses.extend(
        [
            FakeResponse(redir),
            FakeResponse(
                redir,
                text=(
                    '<input value="1.png" name="files[]">'
                    '<input value="2.png" name="files[]">'
                ),
            ),
            FakeResponse(
                redir + "?ajax=true",
                text=(
                    '<div class="outfile"><img src="//ezgif.com/tmp/out.gif" '
                    'style="width: 100px"></div>'
                ),
            ),
        ]
    )

    result = ezgif.render(
        type="gif",
        delay=150,
        files=[
            {"data": b"one", "name": "1.png", "delay": 100},
            {"data": b"two", "name": "2.png"},
        ],
    )

    assert result == "https://ezgif.com/tmp/out.gif"

    first = calls[0]
    assert first["url"] == "https://ezgif.com/maker"
    assert first["method"] == "POST"
    assert first["files"] == [
        ("files[]", ("1.png", b"one")),
        ("files[]", ("2.png", b"two")),
        ("msort", (None, "1")),
        ("upload", (None, "Upload and make a GIF!")),
    ]

    assert calls[1]["method"] == "GET"
    assert calls[1]["url"] == redir

    pairs = calls[2]["data"]
    assert calls[2]["url"] == redir + "?ajax=true"
    assert ("delay", "150") in pairs
    assert ("dfrom", "1") in pairs
    assert ("dto", "5") in pairs
    assert ("fader-delay", "6") in pairs
    assert ("fader-frames", "10") in pairs
    assert ("loop", "0") in pairs
    assert ("nostack", "on") in pairs
    assert ("file", "render1") in pairs
    assert ("delays[]", "100") in pairs
    assert ("delays[]", "150") in pairs
    assert ("files[]", "1.png") in pairs
    assert ("files[]", "2.png") in pairs


def test_render_invalid_type_and_missing_files():
    with pytest.raises(ezgif.EzgifError, match='Invalid rendering type "bmp"'):
        ezgif.render(type="bmp", files=[])

    with pytest.raises(ezgif.EzgifError, match="Invalid rendering type"):
        ezgif.render(files=[])

    with pytest.raises(ezgif.EzgifError, match="files"):
        ezgif.render(type="gif")

    with pytest.raises(ezgif.EzgifError, match=r"files\[0\]"):
        ezgif.render(type="gif", files=[{"name": "1.png"}])

    with pytest.raises(ezgif.EzgifError, match=r"files\[0\]"):
        ezgif.render(type="gif", files=[{"data": b"x"}])


def test_render_uses_zero_delay_when_provided(mock_requests):
    calls, responses = mock_requests
    redir = "https://ezgif.com/webp-maker/r.html"
    responses.extend(
        [
            FakeResponse(redir),
            FakeResponse(redir, text=""),
            FakeResponse(
                redir + "?ajax=true",
                text='<div class="outfile"><img src="//ezgif.com/tmp/o.webp" style="width: 1px">',
            ),
        ]
    )

    ezgif.render(
        type="webp",
        files=[{"data": b"x", "name": "x.png", "delay": 0}],
    )
    pairs = calls[2]["data"]
    assert ("delays[]", "0") in pairs


def test_overlay_success(mock_requests):
    calls, responses = mock_requests
    redir = "https://ezgif.com/overlay/base.html"
    redir_over = "https://ezgif.com/overlay/ov.html"
    responses.extend(
        [
            FakeResponse(redir),
            FakeResponse(redir_over),
            FakeResponse(
                redir_over + "?ajax=true",
                text=(
                    '<img src="//ezgif.com/tmp/final.png" style="width: 10px">'
                    "File size: <strong>12 KB</strong>"
                ),
            ),
        ]
    )

    result = ezgif.overlay(
        file=b"base",
        filename="s.gif",
        overlay={"file": b"over", "filename": "over.png"},
        x=0,
        y=10,
        o_width=200,
    )

    assert result == {"img_url": "https://ezgif.com/tmp/final.png", "size": "12 KB"}
    assert calls[0]["url"] == "https://ezgif.com/overlay"
    assert calls[0]["files"] == [("new-image", ("s.gif", b"base"))]
    assert calls[1]["url"] == redir
    assert calls[1]["files"] == [
        ("new-overlay", ("over.png", b"over")),
        ("overlay", (None, "Upload image!")),
    ]
    assert calls[2]["url"] == redir_over + "?ajax=true"
    assert calls[2]["files"] == [
        ("file", (None, "base")),
        ("overlay-file", (None, "ov")),
        ("posX", (None, "0")),
        ("posY", (None, "10")),
        ("ow", (None, "200")),
        ("oh", (None, "400")),
        ("ajax", (None, "true")),
    ]


def test_overlay_validation_and_missing_result(mock_requests):
    with pytest.raises(ezgif.EzgifError):
        ezgif.overlay(file=b"base", filename="s.gif")
    with pytest.raises(ezgif.EzgifError):
        ezgif.overlay(filename="s.gif", overlay={"file": b"x", "filename": "o.png"})
    with pytest.raises(ezgif.EzgifError):
        ezgif.overlay(
            file=b"base",
            filename="s.gif",
            overlay={"file": b"x"},
        )

    calls, responses = mock_requests
    redir = "https://ezgif.com/overlay/base.html"
    responses.extend(
        [
            FakeResponse(redir),
            FakeResponse(redir),
            FakeResponse(redir + "?ajax=true", text="no image here"),
        ]
    )
    with pytest.raises(ezgif.EzgifError, match="Something unknown happened"):
        ezgif.overlay(
            file=b"base",
            filename="s.gif",
            overlay={"file": b"x", "filename": "o.png"},
        )


def test_optimize_success(mock_requests):
    calls, responses = mock_requests
    redir = "https://ezgif.com/optipng/opt.html"
    responses.extend(
        [
            FakeResponse(redir),
            FakeResponse(
                redir + "?ajax=true",
                text=(
                    '<img src="//ezgif.com/tmp/small.png" style="width: 5px">'
                    "File size: <strong>100 KB</strong> "
                    '(<span class="green">-20%</span>)'
                ),
            ),
        ]
    )

    result = ezgif.optimize(
        type="png", file=b"png", filename="pic.png", level=3
    )

    assert result == {
        "img_url": "https://ezgif.com/tmp/small.png",
        "size": "100 KB",
        "percent": "-20%",
    }
    assert calls[0]["url"] == "https://ezgif.com/optipng"
    assert calls[0]["files"] == [("new-image", ("pic.png", b"png"))]
    assert calls[1]["url"] == redir + "?ajax=true"
    assert calls[1]["files"] == [
        ("file", (None, "opt")),
        ("level", (None, "3")),
        ("ajax", (None, "true")),
    ]


def test_optimize_defaults_to_gif_and_handles_url(mock_requests):
    calls, responses = mock_requests
    redir = "https://ezgif.com/optimize/g.html"
    responses.extend(
        [
            FakeResponse(redir),
            FakeResponse(
                redir + "?ajax=true",
                text='<img src="//ezgif.com/tmp/o.gif" style="width: 1px">',
            ),
        ]
    )

    result = ezgif.optimize(url="https://example.com/a.gif", colors=200)
    assert result["img_url"] == "https://ezgif.com/tmp/o.gif"
    assert result["size"] is None
    assert result["percent"] is None
    assert calls[0]["url"] == "https://ezgif.com/optimize"
    assert calls[0]["files"] == [("new-image-url", (None, "https://example.com/a.gif"))]


def test_optimize_missing_image(mock_requests):
    calls, responses = mock_requests
    redir = "https://ezgif.com/optimize/g.html"
    responses.extend([FakeResponse(redir), FakeResponse(redir, text="nothing")])
    with pytest.raises(ezgif.EzgifError, match="Something unknown happened"):
        ezgif.optimize(url="https://example.com/a.gif")


def test_remove_bg_success(mock_requests):
    calls, responses = mock_requests
    redir = "https://ezgif.com/remove-background/rb.html"
    responses.extend(
        [
            FakeResponse(redir),
            FakeResponse(
                "https://ezgif.com/effects/rb?ajax=true",
                text='<img src="//ezgif.com/tmp/nobg.gif" style="width: 20px">',
            ),
        ]
    )

    result = ezgif.effects.remove_bg(
        url="https://example.com/coins.gif",
        tr_white="on",
        nostack="on",
    )

    assert result == "https://ezgif.com/tmp/nobg.gif"
    assert calls[0]["url"] == "https://ezgif.com/remove-background"
    assert calls[0]["files"] == [
        ("new-image-url", (None, "https://example.com/coins.gif"))
    ]
    assert calls[1]["url"] == "https://ezgif.com/effects/rb?ajax=true"
    assert calls[1]["files"] == [
        ("file", (None, "rb")),
        ("tr_white", (None, "on")),
        ("nostack", (None, "on")),
    ]


def test_remove_bg_file_and_error(mock_requests):
    calls, responses = mock_requests
    redir = "https://ezgif.com/remove-background/rb2.html"
    responses.extend(
        [
            FakeResponse(redir),
            FakeResponse(
                "https://ezgif.com/effects/rb2?ajax=true",
                text="no image",
            ),
        ]
    )
    with pytest.raises(ezgif.EzgifError, match="Something unknown happened"):
        ezgif.remove_bg(file=b"img", filename="a.png", tr_white="on")
    assert calls[0]["files"] == [("new-image", ("a.png", b"img"))]


def test_text_overlay_success(mock_requests):
    calls, responses = mock_requests
    redir = "https://ezgif.com/add-text/txt.html"
    responses.extend(
        [
            FakeResponse(redir),
            FakeResponse(
                redir,
                json_data={
                    "image": '<img src="//ezgif.com/tmp/txt-123.png" alt="">'
                },
            ),
            FakeResponse(
                redir + "?ajax=true",
                text=(
                    '<img src="//ezgif.com/tmp/final.png" style="width: 10px">'
                    "File size: <strong>10 KB</strong>"
                ),
            ),
        ]
    )

    result = ezgif.text_overlay(
        file=b"png",
        filename="pic.png",
        text="Hello World",
        size=50,
    )

    assert result == {
        "img_url": "https://ezgif.com/tmp/final.png",
        "txt_url": "https://ezgif.com/tmp/txt-123.png",
        "size": "10 KB",
    }
    assert calls[0]["url"] == "https://ezgif.com/add-text"
    assert calls[0]["files"] == [("new-image", ("pic.png", b"png"))]

    assert calls[1]["url"] == redir
    pairs = dict(calls[1]["data"])
    assert pairs["file"] == "txt"
    assert pairs["text"] == "Hello World"
    assert pairs["size"] == "50"
    assert pairs["font"] == "Impact"
    assert pairs["align"] == "center"
    assert pairs["color"] == "White"
    assert pairs["border"] == "4"
    assert pairs["op"] == "100"
    assert pairs["fnum"] == "1"
    assert "url" not in pairs
    assert "filename" not in pairs

    assert calls[2]["url"] == redir + "?ajax=true"
    assert calls[2]["files"] == [
        ("file", (None, "txt")),
        ("f1[frame]", (None, "1")),
        ("f1[left]", (None, "0")),
        ("f1[top]", (None, "0")),
        ("f1[dragged]", (None, "0")),
        ("f1[file]", (None, "txt-123.png")),
        ("f1[text]", (None, "Hello World")),
        ("f1[size]", (None, "50")),
        ("f1[from]", (None, "1")),
        ("f1[to]", (None, "end")),
        ("f1[font]", (None, "Impact")),
        ("f1[align]", (None, "center")),
        ("f1[border]", (None, "4")),
        ("f1[color]", (None, "White")),
        ("f1[op]", (None, "100")),
        ("ajax", (None, "true")),
    ]


def test_text_overlay_alias_and_bad_json(mock_requests):
    assert ezgif.textOverlay is ezgif.text_overlay

    calls, responses = mock_requests
    redir = "https://ezgif.com/add-text/t.html"
    responses.extend(
        [
            FakeResponse(redir),
            FakeResponse(redir, json_data={"nope": 1}),
        ]
    )
    with pytest.raises(ezgif.EzgifError, match="Something unknown happened"):
        ezgif.text_overlay(url="https://example.com/a.png", text="hi")

    calls, responses = mock_requests
    responses.extend(
        [
            FakeResponse(redir),
            FakeResponse(
                redir,
                json_data={"image": '<img src="//ezgif.com/other/a.png" alt="">'},
            ),
        ]
    )
    with pytest.raises(ezgif.EzgifError, match="Something unknown happened"):
        ezgif.text_overlay(url="https://example.com/a.png", text="hi")


def test_public_exports():
    for name in (
        "convert",
        "render",
        "overlay",
        "optimize",
        "text_overlay",
        "remove_bg",
        "effects",
        "EzgifError",
    ):
        assert hasattr(ezgif, name)
    assert callable(ezgif.effects.remove_bg)
