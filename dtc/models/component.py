"""Component data models."""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Literal


@dataclass
class ComponentProp:
    """A component prop definition."""

    name: str
    prop_type: str  # string, number, boolean, enum
    required: bool = False
    default: Optional[Any] = None
    description: Optional[str] = None
    enum_values: Optional[List[str]] = None  # For enum type


@dataclass
class StyleRule:
    """A single CSS style rule."""

    property: str
    value: str


@dataclass
class ComponentVariant:
    """A variant of a component (e.g., primary, secondary)."""

    name: str
    styles: Dict[str, str] = field(default_factory=dict)  # CSS property -> value
    description: Optional[str] = None


@dataclass
class SlotDefinition:
    """A slot in a component (leading icon, body, etc.)."""

    name: str
    description: Optional[str] = None
    required: bool = False


@dataclass
class ComponentDef:
    """Definition of a generated component."""

    name: str
    framework: Literal["react", "vue"]
    html_tag: str = "div"  # semantic HTML tag
    props: List[ComponentProp] = field(default_factory=list)
    variants: List[ComponentVariant] = field(default_factory=list)
    slots: List[SlotDefinition] = field(default_factory=list)
    styles: Dict[str, str] = field(default_factory=dict)  # base styles
    accessibility: Dict[str, str] = field(default_factory=dict)  # ARIA attributes
    description: Optional[str] = None
    children: Optional[str] = None  # inner content description

    def add_prop(
        self,
        name: str,
        prop_type: str,
        required: bool = False,
        default: Optional[Any] = None,
        description: Optional[str] = None,
        enum_values: Optional[List[str]] = None,
    ) -> None:
        self.props.append(
            ComponentProp(
                name=name,
                prop_type=prop_type,
                required=required,
                default=default,
                description=description,
                enum_values=enum_values,
            )
        )


@dataclass
class FigmaNode:
    """A parsed Figma node for code generation."""

    id: str
    name: str
    type: str  # FRAME, GROUP, COMPONENT, TEXT, etc.
    fills: List[Dict[str, Any]] = field(default_factory=list)
    strokes: List[Dict[str, Any]] = field(default_factory=list)
    effects: List[Dict[str, Any]] = field(default_factory=list)
    absoluteBoundingBox: Optional[Dict[str, float]] = None
    padding: Dict[str, float] = field(default_factory=dict)
    layoutMode: Optional[str] = None
    itemSpacing: float = 0
    children: List["FigmaNode"] = field(default_factory=list)
    componentProps: Dict[str, Any] = field(default_factory=dict)
    textStyle: Optional[Dict[str, Any]] = None
    cornerRadius: float = 0
    strokeWeight: float = 0

    def parse_fills(self) -> Dict[str, Any]:
        """Parse fills into a usable format."""
        result = {}
        for fill in self.fills:
            if fill.get("visible", True) is False:
                continue
            fill_type = fill.get("type", "SOLID")
            if fill_type == "SOLID":
                color = fill.get("color", {})
                r = color.get("r", 0)
                g = color.get("g", 0)
                b = color.get("b", 0)
                a = fill.get("opacity", 1)
                hex_color = self._rgba_to_hex(r, g, b, a)
                result["backgroundColor"] = hex_color
            # Additional fill types can be handled here
        return result

    def parse_strokes(self) -> Dict[str, Any]:
        """Parse strokes into a usable format."""
        result = {}
        for stroke in self.strokes:
            if stroke.get("visible", True) is False:
                continue
            stroke_type = stroke.get("type", "SOLID")
            if stroke_type == "SOLID":
                color = stroke.get("color", {})
                r = color.get("r", 0)
                g = color.get("g", 0)
                b = color.get("b", 0)
                a = stroke.get("opacity", 1)
                hex_color = self._rgba_to_hex(r, g, b, a)
                result["borderColor"] = hex_color
                if self.strokeWeight > 0:
                    result["borderWidth"] = f"{self.strokeWeight}px"
                if self.cornerRadius > 0:
                    result["borderRadius"] = f"{self.cornerRadius}px"
        return result

    def parse_effects(self) -> Dict[str, Any]:
        """Parse effects (shadows) into CSS."""
        result = {}
        for effect in self.effects:
            if effect.get("visible", True) is False:
                continue
            effect_type = effect.get("type")
            if effect_type == "DROP_SHADOW":
                shadow = effect.get("shadow", {})
                color = shadow.get("color", {})
                r = color.get("r", 0)
                g = color.get("g", 0)
                b = color.get("b", 0)
                a = color.get("a", 0.15)
                hex_color = self._rgba_to_hex(r, g, b, a)
                x = shadow.get("offset", {}).get("x", 0)
                y = shadow.get("offset", {}).get("y", 4)
                blur = shadow.get("radius", 8)
                spread = shadow.get("spread", 0)
                result["boxShadow"] = f"{x}px {y}px {blur}px {spread}px {hex_color}"
            elif effect_type == "INNER_SHADOW":
                # Handle inner shadow similarly
                pass
        return result

    @staticmethod
    def _rgba_to_hex(r: float, g: float, b: float, a: float = 1.0) -> str:
        """Convert RGBA values to hex color."""
        # Convert from 0-1 range to 0-255
        ri = int(round(r * 255))
        gi = int(round(g * 255))
        bi = int(round(b * 255))

        if a < 1.0:
            return f"rgba({ri}, {gi}, {bi}, {a})"
        return f"#{ri:02x}{gi:02x}{bi:02x}"


@dataclass
class FigmaStyle:
    """Parsed Figma style data."""

    name: str
    style_type: str  # FILL, TEXT, EFFECT, GRID
    fill_color: Optional[str] = None
    font_size: Optional[float] = None
    font_family: Optional[str] = None
    font_weight: Optional[int] = None
    line_height: Optional[float] = None
    letter_spacing: Optional[float] = None
    effects: List[str] = field(default_factory=list)
    tokens: Dict[str, str] = field(default_factory=dict)  # Mapped token names