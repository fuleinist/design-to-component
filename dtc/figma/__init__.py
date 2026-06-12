# dtc/figma/__init__.py
from dtc.figma.client import FigmaClient
from dtc.figma.parser import FigmaParser, FigmaParserError

__all__ = ["FigmaClient", "FigmaParser", "FigmaParserError"]