"""Tests for design token models."""

import pytest
from dtc.models.design_token import DesignToken, DesignTokenSet


class TestDesignToken:
    def test_create_token(self):
        token = DesignToken(
            name="color.primary.500",
            value="#6366f1",
            token_type="color",
            description="Primary color",
        )
        assert token.name == "color.primary.500"
        assert token.value == "#6366f1"
        assert token.token_type == "color"
        assert token.resolved is False

    def test_token_with_alias(self):
        token = DesignToken(
            name="color.primary",
            value="{color.base.500}",
            token_type="color",
            alias="{color.base.500}",
        )
        assert token.alias == "{color.base.500}"
        assert token.resolved is False

    def test_resolved_value_property(self):
        token = DesignToken(name="test", value="#000", token_type="color")
        assert token.resolved_value == "#000"

        token._resolved_value = "#fff"
        token.resolved = True
        assert token.resolved_value == "#fff"


class TestDesignTokenSet:
    def test_create_empty_set(self):
        ts = DesignTokenSet(name="colors")
        assert ts.name == "colors"
        assert len(ts.tokens) == 0

    def test_add_token(self):
        ts = DesignTokenSet(name="colors")
        token = DesignToken(name="primary", value="#000", token_type="color")
        ts.add_token(token)

        assert "primary" in ts.tokens
        assert ts.get_token("primary") == token

    def test_get_missing_token(self):
        ts = DesignTokenSet(name="colors")
        assert ts.get_token("missing") is None

    def test_resolve_all(self):
        from dtc.tokens.resolver import TokenResolver
        ts = DesignTokenSet(name="colors")
        resolver = TokenResolver()
        resolver.register("color.base.500", "#6366f1")

        token = DesignToken(
            name="color.primary",
            value="{color.base.500}",
            token_type="color",
            alias="{color.base.500}",
        )
        ts.add_token(token)

        ts.resolve_all(resolver)
        assert ts.tokens["color.primary"].resolved is True
        assert ts.tokens["color.primary"]._resolved_value == "#6366f1"