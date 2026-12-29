"""Unofficial Python API for ezgif.com."""

from . import effects
from .convert import convert
from .effects import remove_bg
from .errors import EzgifError
from .optimize import optimize
from .overlay import overlay
from .render import render
from .text_overlay import text_overlay

# Backwards-compatible alias for users migrating from the JavaScript package.
textOverlay = text_overlay

__version__ = "2.0.2"

__all__ = [
    "EzgifError",
    "convert",
    "effects",
    "optimize",
    "overlay",
    "remove_bg",
    "render",
    "textOverlay",
    "text_overlay",
    "__version__",
]
