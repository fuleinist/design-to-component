# dtc/__init__.py
"""Design-to-component: Figma API to React/Vue component generator."""

__version__ = "0.1.0"
__author__ = "DTC Team"

from dtc.figma import FigmaClient, FigmaParser
from dtc.tokens import TokenLoader, TokenResolver
from dtc.generator import ReactGenerator, VueGenerator, GenerationContext

__all__ = [
    "FigmaClient",
    "FigmaParser",
    "TokenLoader",
    "TokenResolver",
    "ReactGenerator",
    "VueGenerator",
    "GenerationContext",
]