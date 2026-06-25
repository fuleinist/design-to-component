"""Parse Figma node data into intermediate representation."""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


class FigmaParserError(Exception):
    """Raised when Figma data parsing fails."""
    pass


@dataclass
class ParsedFigmaNode:
    """A parsed and cleaned Figma node."""

    id: str
    name: str
    type: str
    # Layout
    x: float = 0
    y: float = 0
    width: float = 0
    height: float = 0
    rotation: float = 0
    # Fill/stroke
    fills: List[Dict[str, Any]] = field(default_factory=list)
    strokes: List[Dict[str, Any]] = field(default_factory=list)
    strokeWeight: float = 0
    cornerRadius: float = 0
    # Effects
    effects: List[Dict[str, Any]] = field(default_factory=list)
    # Layout modes
    layoutMode: Optional[str] = None  # HORIZONTAL, VERTICAL, NONE
    primaryAxisSizingMode: Optional[str] = None  # FIXED, AUTO
    counterAxisSizingMode: Optional[str] = None
    paddingLeft: float = 0
    paddingRight: float = 0
    paddingTop: float = 0
    paddingBottom: float = 0
    itemSpacing: float = 0
    # Text
    textStyleId: Optional[str] = None
    characters: Optional[str] = None
    fontSize: Optional[float] = None
    lineHeight: Optional[float] = None
    letterSpacing: Optional[float] = None
    textAlignHorizontal: Optional[str] = None
    textAlignVertical: Optional[str] = None
    # Children
    children: List["ParsedFigmaNode"] = field(default_factory=list)
    # Component refs
    componentId: Optional[str] = None
    # Raw for extensions
    raw: Dict[str, Any] = field(default_factory=dict)

    def is_visible(self) -> bool:
        """Check if the node is visible."""
        return self.raw.get("visible", True) is not False

    def is_leaf(self) -> bool:
        """Check if this is a leaf node (no children)."""
        return len(self.children) == 0


class FigmaParser:
    """Parse Figma API responses into clean data structures."""

    def __init__(self) -> None:
        self._styles_cache: Dict[str, Dict[str, Any]] = {}
        self._component_cache: Dict[str, Dict[str, Any]] = {}

    def load_styles(self, styles: Dict[str, Any]) -> None:
        """Load Figma styles for reference during parsing."""
        for style_id, style_data in styles.items():
            self._styles_cache[style_id] = style_data

    def load_components(self, components: Dict[str, Any]) -> None:
        """Load Figma components for reference during parsing."""
        for component_id, component_data in components.items():
            self._component_cache[component_id] = component_data

    def parse_file(self, file_data: Dict[str, Any]) -> List[ParsedFigmaNode]:
        """
        Parse a complete Figma file document.

        Args:
            file_data: Raw Figma file API response

        Returns:
            List of top-level parsed nodes
        """
        document = file_data.get("document", {})
        self.load_components(file_data.get("components", {}))
        self.load_styles(file_data.get("styles", {}))
        return self.parse_nodes(document.get("children", []))

    def parse_nodes(self, nodes: List[Dict[str, Any]]) -> List[ParsedFigmaNode]:
        """Parse a list of Figma nodes recursively."""
        result = []
        for node in nodes:
            parsed = self.parse_node(node)
            if parsed:
                result.append(parsed)
        return result

    def parse_node(self, node: Dict[str, Any]) -> Optional[ParsedFigmaNode]:
        """
        Parse a single Figma node.

        Args:
            node: Raw node data from Figma API

        Returns:
            ParsedFigmaNode or None if node should be skipped
        """
        if not node:
            return None

        node_type = node.get("type", "")
        name = node.get("name", "")
        visible = node.get("visible", True)

        # Skip invisible nodes
        if visible is False:
            return None

        # Parse absolute bounding box
        bbox = node.get("absoluteBoundingBox", {}) or {}
        layoutMode = node.get("layoutMode")
        paddingLeft = node.get("paddingLeft", 0)
        paddingRight = node.get("paddingRight", 0)
        paddingTop = node.get("paddingTop", 0)
        paddingBottom = node.get("paddingBottom", 0)
        itemSpacing = node.get("itemSpacing", 0)

        # Parse fills - handle both array and single value
        fills = node.get("fills", [])
        if isinstance(fills, dict):
            fills = [fills]
        strokes = node.get("strokes", [])
        if isinstance(strokes, dict):
            strokes = [strokes]

        # Parse effects
        effects = node.get("effects", [])
        if isinstance(effects, dict):
            effects = [effects]

        # Parse text-specific fields
        characters = None
        fontSize = None
        lineHeight = None
        letterSpacing = None
        textAlignHorizontal = None
        textAlignVertical = None
        if node_type == "TEXT":
            character_style = node.get("style", {}) or {}
            characters = node.get("characters")
            fontSize = character_style.get("fontSize")
            lineHeight = character_style.get("lineHeightPx")
            letterSpacing = character_style.get("letterSpacing")
            textAlignHorizontal = character_style.get("textAlignHorizontal")
            textAlignVertical = character_style.get("textAlignVertical")

        parsed = ParsedFigmaNode(
            id=node.get("id", ""),
            name=name,
            type=node_type,
            x=bbox.get("x", 0) or 0,
            y=bbox.get("y", 0) or 0,
            width=bbox.get("width", 0) or 0,
            height=bbox.get("height", 0) or 0,
            rotation=node.get("rotation", 0) or 0,
            fills=fills,
            strokes=strokes,
            strokeWeight=node.get("strokeWeight", 0) or 0,
            cornerRadius=node.get("cornerRadius", 0) or 0,
            effects=effects,
            layoutMode=layoutMode,
            primaryAxisSizingMode=node.get("primaryAxisSizingMode"),
            counterAxisSizingMode=node.get("counterAxisSizingMode"),
            paddingLeft=paddingLeft,
            paddingRight=paddingRight,
            paddingTop=paddingTop,
            paddingBottom=paddingBottom,
            itemSpacing=itemSpacing,
            textStyleId=node.get("textStyleId"),
            characters=characters,
            fontSize=fontSize,
            lineHeight=lineHeight,
            letterSpacing=letterSpacing,
            textAlignHorizontal=textAlignHorizontal,
            textAlignVertical=textAlignVertical,
            componentId=node.get("componentId"),
            raw=node,
        )

        # Parse children recursively
        children = node.get("children", [])
        if children:
            parsed.children = [
                child for child in self.parse_nodes(children)
                if child is not None
            ]

        return parsed

    def find_components(self, nodes: List[ParsedFigmaNode]) -> List[ParsedFigmaNode]:
        """Find all component nodes in a tree."""
        result = []
        for node in nodes:
            if node.type == "COMPONENT" or node.type == "COMPONENT_SET":
                result.append(node)
            result.extend(self.find_components(node.children))
        return result

    def find_frames(self, nodes: List[ParsedFigmaNode]) -> List[ParsedFigmaNode]:
        """Find all frame nodes in a tree."""
        result = []
        for node in nodes:
            if node.type == "FRAME" or node.type == "GROUP":
                result.append(node)
            result.extend(self.find_frames(node.children))
        return result

    def extract_component_def(
        self,
        node: ParsedFigmaNode,
        style_overrides: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Extract component definition from a parsed Figma node.

        Args:
            node: The parsed Figma node
            style_overrides: Optional style overrides from Figma styles

        Returns:
            Dict suitable for component generation
        """
        fills = self._parse_fills(node.fills)
        strokes = self._parse_strokes(node.strokes, node.strokeWeight, node.cornerRadius)
        effects = self._parse_effects(node.effects)
        typography = self._parse_typography(node)

        result = {
            "name": self._clean_name(node.name),
            "type": node.type,
            "fills": fills,
            "strokes": strokes,
            "effects": effects,
            "typography": typography,
            "layout": {
                "width": node.width,
                "height": node.height,
                "padding": {
                    "left": node.paddingLeft,
                    "right": node.paddingRight,
                    "top": node.paddingTop,
                    "bottom": node.paddingBottom,
                },
                "itemSpacing": node.itemSpacing,
                "layoutMode": node.layoutMode,
            },
        }

        if node.children:
            result["children"] = [
                self.extract_component_def(child) for child in node.children
            ]

        return result

    def _parse_fills(self, fills: List[Dict[str, Any]]) -> List[Dict[str, str]]:
        """Parse fill colors to CSS values."""
        result = []
        for fill in fills:
            if not fill or fill.get("visible", True) is False:
                continue
            fill_type = fill.get("type", "SOLID")
            if fill_type == "SOLID":
                color = fill.get("color", {})
                opacity = fill.get("opacity", 1.0)
                css_color = self._rgba_to_css(color, opacity)
                result.append({"type": "solid", "color": css_color})
        return result

    def _parse_strokes(
        self,
        strokes: List[Dict[str, Any]],
        strokeWeight: float,
        cornerRadius: float,
    ) -> Dict[str, str]:
        """Parse strokes to CSS values."""
        result = {}
        for stroke in strokes:
            if not stroke or stroke.get("visible", True) is False:
                continue
            stroke_type = stroke.get("type", "SOLID")
            if stroke_type == "SOLID":
                color = stroke.get("color", {})
                opacity = stroke.get("opacity", 1.0)
                result["borderColor"] = self._rgba_to_css(color, opacity)
                if strokeWeight > 0:
                    result["borderWidth"] = f"{strokeWeight}px"
                if cornerRadius > 0:
                    result["borderRadius"] = f"{cornerRadius}px"
        return result

    def _parse_effects(self, effects: List[Dict[str, Any]]) -> List[str]:
        """Parse effects (shadows) to CSS values."""
        result = []
        for effect in effects:
            if not effect or effect.get("visible", True) is False:
                continue
            effect_type = effect.get("type")
            if effect_type == "DROP_SHADOW":
                shadow = effect.get("shadow", {})
                color = shadow.get("color", {})
                opacity = color.get("a", 0.15)
                # Convert to CSS rgba
                r = int(color.get("r", 0) * 255)
                g = int(color.get("g", 0) * 255)
                b = int(color.get("b", 0) * 255)
                offset_x = shadow.get("offset", {}).get("x", 0)
                offset_y = shadow.get("offset", {}).get("y", 4)
                blur = shadow.get("radius", 8)
                spread = shadow.get("spread", 0)
                css = f"{offset_x}px {offset_y}px {blur}px {spread}px rgba({r},{g},{b},{opacity})"
                result.append(css)
        return result

    def _parse_typography(self, node: ParsedFigmaNode) -> Optional[Dict[str, Any]]:
        """Parse text node typography."""
        if node.type != "TEXT" or not node.characters:
            return None

        return {
            "text": node.characters,
            "fontSize": node.fontSize,
            "lineHeight": node.lineHeight,
            "letterSpacing": node.letterSpacing,
            "textAlign": node.textAlignHorizontal,
        }

    @staticmethod
    def _rgba_to_css(color: Dict[str, float], opacity: float = 1.0) -> str:
        """Convert Figma color dict to CSS color string."""
        r = int(color.get("r", 0) * 255)
        g = int(color.get("g", 0) * 255)
        b = int(color.get("b", 0) * 255)
        if opacity < 1.0:
            return f"rgba({r},{g},{b},{opacity})"
        return f"#{r:02x}{g:02x}{b:02x}"

    @staticmethod
    def _clean_name(name: str) -> str:
        """Clean a Figma name for use as code identifier."""
        # Remove numbers prefix like "1:", "2:" 
        import re
        name = re.sub(r"^\d+:?\s*", "", name)
        # Replace spaces/special chars with PascalCase
        words = re.findall(r"[A-Z][a-z]*|[a-z]+", name)
        return "".join(word.capitalize() for word in words if word)