"""Generation context builder for code generation."""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from dtc.models.component import ComponentDef, ComponentProp, ComponentVariant, SlotDefinition


@dataclass
class GenerationContext:
    """
    Context passed to code generators.

    Contains all information needed to render a component template.
    """

    # Basic info
    component_name: str
    framework: str  # "react" or "vue"

    # Description
    description: Optional[str] = None
    html_tag: str = "div"

    # Props
    props: List[Dict[str, Any]] = field(default_factory=list)

    # Variants
    variants: List[Dict[str, Any]] = field(default_factory=list)

    # Slots
    slots: List[Dict[str, Any]] = field(default_factory=list)

    # Base styles
    styles: Dict[str, str] = field(default_factory=dict)

    # Accessibility
    aria: Dict[str, str] = field(default_factory=dict)
    role: Optional[str] = None

    # Children description
    children: Optional[str] = None

    # Token mappings
    tokens: Dict[str, str] = field(default_factory=dict)

    # Meta
    author: str = "dtc"
    version: str = "1.0.0"

    def add_prop(
        self,
        name: str,
        prop_type: str,
        required: bool = False,
        default: Optional[Any] = None,
        description: Optional[str] = None,
        enum_values: Optional[List[str]] = None,
    ) -> None:
        """Add a prop to the context."""
        prop = {
            "name": name,
            "type": prop_type,
            "required": required,
            "default": default,
            "description": description,
        }
        if enum_values:
            prop["enum_values"] = enum_values
        if default is not None:
            prop["has_default"] = True
        else:
            prop["has_default"] = False
        self.props.append(prop)

    def add_variant(self, name: str, styles: Dict[str, str], description: Optional[str] = None) -> None:
        """Add a variant to the context."""
        self.variants.append({
            "name": name,
            "styles": styles,
            "description": description,
        })

    def add_slot(self, name: str, required: bool = False, description: Optional[str] = None) -> None:
        """Add a slot to the context."""
        self.slots.append({
            "name": name,
            "required": required,
            "description": description,
        })

    def add_style(self, property: str, value: str) -> None:
        """Add a base style."""
        self.styles[property] = value

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dict for template rendering."""
        return {
            "component_name": self.component_name,
            "framework": self.framework,
            "description": self.description,
            "html_tag": self.html_tag,
            "props": self.props,
            "variants": self.variants,
            "slots": self.slots,
            "styles": self.styles,
            "aria": self.aria,
            "role": self.role,
            "children": self.children,
            "tokens": self.tokens,
            "author": self.author,
            "version": self.version,
        }


def build_button_context() -> GenerationContext:
    """Build generation context for a Button component."""
    ctx = GenerationContext(
        component_name="Button",
        framework="react",
        description="A button component with multiple variants and sizes",
        html_tag="button",
    )

    # Props
    ctx.add_prop(
        "variant",
        "string",
        default="'primary'",
        description="Button variant",
        enum_values=["primary", "secondary", "ghost", "danger"],
    )
    ctx.add_prop(
        "size",
        "string",
        default="'md'",
        description="Button size",
        enum_values=["sm", "md", "lg"],
    )
    ctx.add_prop("disabled", "boolean", default="false", description="Disabled state")
    ctx.add_prop("loading", "boolean", default="false", description="Loading state")
    ctx.add_prop("fullWidth", "boolean", default="false", description="Full width")
    ctx.add_prop("children", "ReactNode", required=True, description="Button content")

    # Slots
    ctx.add_slot("leadingIcon", description="Icon before the text")
    ctx.add_slot("trailingIcon", description="Icon after the text")

    # Variants
    ctx.add_variant("primary", {
        "backgroundColor": "#6366f1",
        "color": "#ffffff",
    }, "Primary action button")
    ctx.add_variant("secondary", {
        "backgroundColor": "#e2e8f0",
        "color": "#0f172a",
    }, "Secondary action button")
    ctx.add_variant("ghost", {
        "backgroundColor": "transparent",
        "color": "#6366f1",
        "border": "1px solid #6366f1",
    }, "Ghost style button")
    ctx.add_variant("danger", {
        "backgroundColor": "#ef4444",
        "color": "#ffffff",
    }, "Danger/delete action button")

    # Base styles
    ctx.add_style("display", "inline-flex")
    ctx.add_style("alignItems", "center")
    ctx.add_style("justifyContent", "center")
    ctx.add_style("borderRadius", "6px")
    ctx.add_style("fontWeight", "500")
    ctx.add_style("cursor", "pointer")
    ctx.add_style("transition", "all 150ms cubic-bezier(0.4, 0, 0.2, 1)")

    # Sizes
    ctx.styles["--button-height-sm"] = "32px"
    ctx.styles["--button-height-md"] = "40px"
    ctx.styles["--button-height-lg"] = "48px"

    # Accessibility
    ctx.aria["disabled"] = "disabled"
    ctx.aria["busy"] = "loading"

    return ctx


def build_input_context() -> GenerationContext:
    """Build generation context for an Input component."""
    ctx = GenerationContext(
        component_name="Input",
        framework="react",
        description="An input component with multiple variants and states",
        html_tag="input",
    )

    # Props
    ctx.add_prop("type", "string", default="'text'", description="Input type", enum_values=["text", "email", "password", "search", "number"])
    ctx.add_prop("variant", "string", default="'outlined'", description="Input variant", enum_values=["outlined", "filled"])
    ctx.add_prop("size", "string", default="'md'", description="Input size", enum_values=["sm", "md", "lg"])
    ctx.add_prop("label", "string", description="Input label")
    ctx.add_prop("placeholder", "string", description="Input placeholder")
    ctx.add_prop("value", "string", description="Input value")
    ctx.add_prop("disabled", "boolean", default="false", description="Disabled state")
    ctx.add_prop("error", "string", description="Error message")

    # Slots
    ctx.add_slot("leadingIcon", description="Icon before the input")
    ctx.add_slot("trailingIcon", description="Icon after the input")

    # Variants
    ctx.add_variant("outlined", {
        "border": "1px solid #e2e8f0",
        "borderRadius": "6px",
    }, "Outlined style")
    ctx.add_variant("filled", {
        "backgroundColor": "#f8fafc",
        "border": "1px solid transparent",
        "borderRadius": "6px",
    }, "Filled style")

    # Base styles
    ctx.add_style("width", "100%")
    ctx.add_style("padding", "8px 12px")
    ctx.add_style("fontSize", "14px")
    ctx.add_style("transition", "all 150ms cubic-bezier(0.4, 0, 0.2, 1)")

    return ctx


def build_card_context() -> GenerationContext:
    """Build generation context for a Card component."""
    ctx = GenerationContext(
        component_name="Card",
        framework="react",
        description="A card component with header, body, and footer slots",
        html_tag="div",
    )

    # Props
    ctx.add_prop("variant", "string", default="'elevated'", description="Card variant", enum_values=["elevated", "outlined"])
    ctx.add_prop("padding", "string", default="'md'", description="Card padding", enum_values=["none", "sm", "md", "lg"])
    ctx.add_prop("children", "ReactNode", description="Card content")

    # Slots
    ctx.add_slot("header", description="Card header")
    ctx.add_slot("body", description="Card body content")
    ctx.add_slot("footer", description="Card footer")

    # Variants
    ctx.add_variant("elevated", {
        "backgroundColor": "#ffffff",
        "boxShadow": "0 1px 3px 0 rgba(0, 0, 0, 0.1)",
        "borderRadius": "8px",
    }, "Elevated card with shadow")
    ctx.add_variant("outlined", {
        "backgroundColor": "#ffffff",
        "border": "1px solid #e2e8f0",
        "borderRadius": "8px",
    }, "Outlined card with border")

    # Base styles
    ctx.add_style("overflow", "hidden")

    return ctx


def build_text_context() -> GenerationContext:
    """Build generation context for a Text component."""
    ctx = GenerationContext(
        component_name="Text",
        framework="react",
        description="A text component for displaying text with various sizes and colors",
        html_tag="p",
    )

    # Props
    ctx.add_prop("as", "string", default="'p'", description="HTML element to render")
    ctx.add_prop("size", "string", default="'base'", description="Text size", enum_values=["xs", "sm", "base", "lg", "xl", "2xl", "3xl", "4xl"])
    ctx.add_prop("color", "string", default="'primary'", description="Text color", enum_values=["primary", "secondary", "accent", "success", "warning", "danger"])
    ctx.add_prop("weight", "string", default="'normal'", description="Font weight", enum_values=["normal", "medium", "semibold", "bold"])
    ctx.add_prop("children", "ReactNode", required=True, description="Text content")

    # Base styles
    ctx.add_style("margin", "0")

    return ctx


def build_heading_context() -> GenerationContext:
    """Build generation context for a Heading component."""
    ctx = GenerationContext(
        component_name="Heading",
        framework="react",
        description="A heading component for page sections",
        html_tag="h2",
    )

    # Props
    ctx.add_prop("as", "string", default="'h2'", description="HTML element to render", enum_values=["h1", "h2", "h3", "h4", "h5", "h6"])
    ctx.add_prop("size", "string", default="'xl'", description="Heading size", enum_values=["xs", "sm", "base", "lg", "xl", "2xl", "3xl", "4xl"])
    ctx.add_prop("children", "ReactNode", required=True, description="Heading content")

    # Base styles
    ctx.add_style("margin", "0")
    ctx.add_style("fontWeight", "600")

    return ctx


# Registry of standard component builders
COMPONENT_BUILDERS = {
    "Button": build_button_context,
    "Input": build_input_context,
    "Card": build_card_context,
    "Text": build_text_context,
    "Heading": build_heading_context,
}


def build_context(component_name: str, framework: str = "react") -> GenerationContext:
    """
    Build a generation context for a named component.

    Args:
        component_name: Name of the component (e.g., "Button", "Input")
        framework: Target framework ("react" or "vue")

    Returns:
        GenerationContext for the component
    """
    builder = COMPONENT_BUILDERS.get(component_name)
    if builder:
        ctx = builder()
        ctx.framework = framework
        return ctx

    # Default context for unknown components
    ctx = GenerationContext(
        component_name=component_name,
        framework=framework,
    )
    return ctx