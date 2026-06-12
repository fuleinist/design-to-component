"""Tests for token loader."""

import json
import pytest
from pathlib import Path
from dtc.tokens.loader import TokenLoader, TokenLoaderError
from dtc.tokens.resolver import TokenResolver


class TestTokenLoader:
    def test_flatten_tokens_simple(self):
        loader = TokenLoader()
        tokens = {
            "color": {
                "primary": {
                    "$value": "#6366f1",
                    "$type": "color",
                }
            }
        }

        flat = loader.flatten_tokens(tokens)
        assert "color.primary" in flat
        assert flat["color.primary"] == "#6366f1"

    def test_flatten_tokens_nested(self):
        loader = TokenLoader()
        tokens = {
            "spacing": {
                "xs": 4,
                "sm": 8,
            }
        }

        flat = loader.flatten_tokens(tokens)
        assert flat["spacing.xs"] == 4
        assert flat["spacing.sm"] == 8

    def test_register_primitive_tokens(self):
        loader = TokenLoader()
        tokens = {
            "color": {
                "primary": {
                    "$value": "#6366f1",
                    "$type": "color",
                }
            }
        }

        loader._register_primitive_tokens(tokens)
        assert loader.resolver.has("color.primary") is True
        assert loader.resolver.resolve("color.primary") == "#6366f1"

    def test_resolve_tokens_simple(self):
        loader = TokenLoader()
        tokens = {
            "color": {
                "primary": {
                    "$value": "#6366f1",
                    "$type": "color",
                },
                "secondary": {
                    "$value": "{color.primary}",
                    "$type": "color",
                },
            }
        }

        resolved = loader.resolve_tokens(tokens)
        # After resolution, secondary.$value should be resolved to #6366f1
        assert resolved["color"]["secondary"]["$value"] == "#6366f1"
        # primary should be unchanged
        assert resolved["color"]["primary"]["$value"] == "#6366f1"

    def test_generate_css_variables(self):
        loader = TokenLoader()
        tokens = {
            "color": {
                "primary": {
                    "$value": "#6366f1",
                    "$type": "color",
                },
            },
            "spacing": {
                "sm": {
                    "$value": "8px",
                    "$type": "dimension",
                },
            },
        }

        css = loader.generate_css_variables(tokens)
        assert "--color-primary: rgb(99, 102, 241);" in css
        assert "--spacing-sm: 8px;" in css
        assert ":root {" in css

    def test_hex_to_rgb_css(self):
        loader = TokenLoader()

        result = loader._hex_to_rgb_css("#6366f1")
        assert result == "rgb(99, 102, 241)"

        result = loader._hex_to_rgb_css("#000")
        assert result == "rgb(0, 0, 0)"

        result = loader._hex_to_rgb_css("#fff")
        assert result == "rgb(255, 255, 255)"


class TestTokenLoaderFiles:
    def test_load_file_json(self, tmp_path):
        loader = TokenLoader()
        token_file = tmp_path / "tokens.json"
        token_file.write_text(json.dumps({
            "color": {
                "primary": {"$value": "#6366f1", "$type": "color"}
            }
        }))

        data = loader.load_file(token_file)
        assert "color" in data
        assert data["color"]["primary"]["$value"] == "#6366f1"

    def test_load_file_yaml(self, tmp_path):
        loader = TokenLoader()
        token_file = tmp_path / "tokens.yaml"
        token_file.write_text("""
color:
  primary:
    $value: "#6366f1"
    $type: color
""")

        data = loader.load_file(token_file)
        assert "color" in data

    def test_load_file_not_found(self):
        loader = TokenLoader()
        with pytest.raises(TokenLoaderError, match="not found"):
            loader.load_file("/nonexistent/tokens.json")

    def test_load_and_resolve(self, tmp_path):
        loader = TokenLoader()
        token_file = tmp_path / "tokens.json"
        token_file.write_text(json.dumps({
            "color": {
                "primary": {"$value": "#6366f1", "$type": "color"},
                "secondary": {"$value": "{color.primary}", "$type": "color"},
            }
        }))

        resolved = loader.load_and_resolve(token_file)
        # The alias is resolved
        assert resolved["color"]["secondary"]["$value"] == "#6366f1"


class TestTokenResolver:
    def test_resolve_simple(self):
        resolver = TokenResolver()
        resolver.register("color.primary", "#6366f1")
        assert resolver.resolve("color.primary") == "#6366f1"

    def test_resolve_alias(self):
        resolver = TokenResolver()
        resolver.register("color.primary", "#6366f1")
        resolver.register("color.alias", "{color.primary}")
        assert resolver.resolve("color.alias") == "#6366f1"

    def test_resolve_nested_alias(self):
        resolver = TokenResolver()
        resolver.register("color.a", "#000")
        resolver.register("color.b", "{color.a}")
        resolver.register("color.c", "{color.b}")
        assert resolver.resolve("color.c") == "#000"

    def test_resolve_dict_recursive(self):
        resolver = TokenResolver()
        resolver.register("color.base", "#6366f1")

        data = {
            "button": {
                "bg": "{color.base}",
                "border": "#fff",
            }
        }

        result = resolver.resolve_dict(data)
        assert result["button"]["bg"] == "#6366f1"
        assert result["button"]["border"] == "#fff"

    def test_resolve_list(self):
        resolver = TokenResolver()
        resolver.register("spacing.0", "4px")
        resolver.register("spacing.1", "8px")

        data = {
            "margins": ["{spacing.0}", "{spacing.1}", "16px"]
        }

        result = resolver.resolve_dict(data)
        assert result["margins"][0] == "4px"
        assert result["margins"][1] == "8px"
        assert result["margins"][2] == "16px"

    def test_circular_reference(self):
        resolver = TokenResolver()
        resolver.register("color.a", "{color.b}")
        resolver.register("color.b", "{color.a}")

        with pytest.raises(Exception):
            resolver.resolve("color.a")