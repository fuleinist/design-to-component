"""Tests for component generator."""

import pytest
from dtc.generator.context import (
    GenerationContext,
    build_context,
    build_button_context,
    build_input_context,
    build_card_context,
    COMPONENT_BUILDERS,
)
from dtc.generator.react import ReactGenerator
from dtc.generator.vue import VueGenerator


class TestGenerationContext:
    def test_create_context(self):
        ctx = GenerationContext(
            component_name="Button",
            framework="react",
        )
        assert ctx.component_name == "Button"
        assert ctx.framework == "react"
        assert len(ctx.props) == 0
        assert len(ctx.variants) == 0

    def test_add_prop(self):
        ctx = GenerationContext(component_name="Test", framework="react")
        ctx.add_prop("variant", "string", default="'primary'")
        ctx.add_prop("disabled", "boolean", default="false")

        assert len(ctx.props) == 2
        assert ctx.props[0]["name"] == "variant"
        assert ctx.props[0]["type"] == "string"
        assert ctx.props[0]["has_default"] is True

    def test_add_variant(self):
        ctx = GenerationContext(component_name="Test", framework="react")
        ctx.add_variant("primary", {"background": "#000"})
        ctx.add_variant("secondary", {"background": "#fff"})

        assert len(ctx.variants) == 2
        assert ctx.variants[0]["name"] == "primary"

    def test_add_slot(self):
        ctx = GenerationContext(component_name="Test", framework="react")
        ctx.add_slot("header", required=True)
        ctx.add_slot("footer")

        assert len(ctx.slots) == 2
        assert ctx.slots[0]["required"] is True

    def test_add_style(self):
        ctx = GenerationContext(component_name="Test", framework="react")
        ctx.add_style("display", "flex")
        ctx.add_style("gap", "8px")

        assert ctx.styles["display"] == "flex"
        assert ctx.styles["gap"] == "8px"

    def test_to_dict(self):
        ctx = GenerationContext(component_name="Button", framework="react")
        ctx.add_prop("variant", "string")
        ctx.add_style("display", "inline-flex")

        d = ctx.to_dict()
        assert d["component_name"] == "Button"
        assert len(d["props"]) == 1
        assert d["styles"]["display"] == "inline-flex"


class TestBuildContext:
    def test_build_button_context(self):
        ctx = build_button_context()

        assert ctx.component_name == "Button"
        assert ctx.framework == "react"
        assert ctx.html_tag == "button"
        assert len(ctx.props) > 0
        assert len(ctx.variants) == 4  # primary, secondary, ghost, danger

    def test_build_input_context(self):
        ctx = build_input_context()

        assert ctx.component_name == "Input"
        assert len(ctx.variants) == 2  # outlined, filled

    def test_build_card_context(self):
        ctx = build_card_context()

        assert ctx.component_name == "Card"
        assert len(ctx.slots) == 3  # header, body, footer

    def test_build_context_by_name(self):
        ctx = build_context("Button")
        assert ctx.component_name == "Button"

        ctx = build_context("Button", "vue")
        assert ctx.framework == "vue"

    def test_build_unknown_context(self):
        ctx = build_context("UnknownComponent")
        assert ctx.component_name == "UnknownComponent"
        assert len(ctx.props) == 0

    def test_component_builders_registry(self):
        assert "Button" in COMPONENT_BUILDERS
        assert "Input" in COMPONENT_BUILDERS
        assert "Card" in COMPONENT_BUILDERS
        assert "Unknown" not in COMPONENT_BUILDERS


class TestReactGenerator:
    def test_generate_button(self):
        ctx = build_button_context()
        generator = ReactGenerator()
        output = generator.generate(ctx)

        assert "Button" in output
        assert "React" in output
        assert "styled-components" in output
        assert "variant" in output

    def test_generate_with_variants(self):
        ctx = build_button_context()
        generator = ReactGenerator()
        output = generator.generate(ctx)

        # Check for variant styled-components
        assert "ButtonPrimary" in output
        assert "ButtonSecondary" in output
        assert "#6366f1" in output  # Primary color

    def test_generate_aria_attributes(self):
        """ARIA attributes from context must appear in the rendered JSX."""
        ctx = build_button_context()
        generator = ReactGenerator()
        output = generator.generate(ctx)

        assert 'aria-disabled="disabled"' in output
        assert 'aria-busy="loading"' in output

    def test_generate_to_file(self, tmp_path):
        ctx = build_button_context()
        generator = ReactGenerator()

        output_path = tmp_path / "Button.tsx"
        result = generator.generate_to_file(ctx, output_path)

        assert result == output_path
        assert output_path.exists()
        content = output_path.read_text()
        assert "Button" in content

    def test_generate_index(self, tmp_path):
        generator = ReactGenerator()
        result = generator.generate_index("Button", tmp_path)

        assert result.name == "index.ts"
        content = result.read_text()
        assert "Button" in content

    def test_generate_stories(self, tmp_path):
        ctx = build_button_context()
        generator = ReactGenerator()
        result = generator.generate_stories(ctx, tmp_path)

        assert result.name == "Button.stories.tsx"
        content = result.read_text()
        assert "Story" in content

    def test_generate_test(self, tmp_path):
        ctx = build_button_context()
        generator = ReactGenerator()
        result = generator.generate_test(ctx, tmp_path)

        assert result.name == "Button.test.tsx"
        content = result.read_text()
        assert "describe" in content
        assert "Button" in content

    def test_overwrite_flag(self, tmp_path):
        ctx = build_button_context()
        generator = ReactGenerator()

        output_path = tmp_path / "Button.tsx"
        generator.generate_to_file(ctx, output_path)

        with pytest.raises(FileExistsError):
            generator.generate_to_file(ctx, output_path, overwrite=False)

        # Should not raise with overwrite=True
        generator.generate_to_file(ctx, output_path, overwrite=True)


class TestVueGenerator:
    def test_generate_button(self):
        ctx = build_button_context()
        ctx.framework = "vue"
        generator = VueGenerator()
        output = generator.generate(ctx)

        assert "Button" in output
        assert "<template>" in output
        assert "<script setup" in output
        assert "<style scoped>" in output

    def test_generate_with_variants(self):
        ctx = build_button_context()
        ctx.framework = "vue"
        generator = VueGenerator()
        output = generator.generate(ctx)

        assert "button--primary" in output
        assert "button--secondary" in output
        assert "#6366f1" in output  # Primary color

    def test_generate_to_file(self, tmp_path):
        ctx = build_button_context()
        ctx.framework = "vue"
        generator = VueGenerator()

        output_path = tmp_path / "Button.vue"
        result = generator.generate_to_file(ctx, output_path)

        assert result == output_path
        assert output_path.exists()
        content = output_path.read_text()
        assert "Button" in content

    def test_generate_index(self, tmp_path):
        generator = VueGenerator()
        result = generator.generate_index("Button", tmp_path)

        assert result.name == "index.ts"
        content = result.read_text()
        assert "Button" in content