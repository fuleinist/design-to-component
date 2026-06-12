"""Load and parse design token files."""

from __future__ import annotations
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import yaml


class TokenLoaderError(Exception):
    """Raised when token loading fails."""
    pass


class TokenLoader:
    """
    Load design tokens from JSON/YAML files.

    Supports the Design Token Community Group format:
    https://design-tokens.github.io/community-group/format/
    """

    def __init__(self, resolver: Optional["TokenResolver"] = None) -> None:
        """
        Initialize the token loader.

        Args:
            resolver: Optional TokenResolver instance for alias resolution
        """
        self._resolver = resolver

    @property
    def resolver(self) -> "TokenResolver":
        """Get the resolver, creating one if needed."""
        if self._resolver is None:
            from dtc.tokens.resolver import TokenResolver
            self._resolver = TokenResolver()
        return self._resolver

    def load_file(self, file_path: Union[str, Path]) -> Dict[str, Any]:
        """
        Load a token file (JSON or YAML).

        Args:
            file_path: Path to the token file

        Returns:
            Dict of loaded tokens

        Raises:
            TokenLoaderError: If the file cannot be loaded
        """
        path = Path(file_path)
        if not path.exists():
            raise TokenLoaderError(f"Token file not found: {path}")

        suffix = path.suffix.lower()
        try:
            with open(path, "r", encoding="utf-8") as f:
                if suffix in (".yaml", ".yml"):
                    data = yaml.safe_load(f)
                elif suffix == ".json":
                    data = json.load(f)
                else:
                    raise TokenLoaderError(f"Unsupported file format: {suffix}")

            if not isinstance(data, dict):
                raise TokenLoaderError(f"Token file must contain a dict, got {type(data).__name__}")

            return data

        except (yaml.YAMLError, json.JSONDecodeError) as e:
            raise TokenLoaderError(f"Failed to parse token file: {e}")
        except IOError as e:
            raise TokenLoaderError(f"Failed to read token file: {e}")

    def load_and_resolve(self, file_path: Union[str, Path]) -> Dict[str, Any]:
        """
        Load a token file and resolve all aliases.

        Args:
            file_path: Path to the token file

        Returns:
            Dict with all token aliases resolved
        """
        data = self.load_file(file_path)
        return self.resolve_tokens(data)

    def resolve_tokens(self, tokens: Dict[str, Any]) -> Dict[str, Any]:
        """
        Resolve all token aliases in a token dict.

        Args:
            tokens: Raw token dict (may contain aliases)

        Returns:
            Dict with all aliases resolved to concrete values
        """
        # First pass: collect all $value entries (actual values)
        self._register_primitive_tokens(tokens)

        # Second pass: resolve any aliases
        return self.resolver.resolve_dict(tokens)

    def _register_primitive_tokens(self, tokens: Dict[str, Any], prefix: str = "") -> None:
        """Recursively register primitive token values in the resolver."""
        for key, value in tokens.items():
            full_key = f"{prefix}.{key}" if prefix else key

            if isinstance(value, dict):
                # Check if this is a primitive token (has $value)
                if "$value" in value:
                    raw_value = value["$value"]
                    # Store primitive value directly
                    self.resolver.register(full_key, raw_value)
                    # If it has $type, store that too
                    if "$type" in value:
                        self.resolver.register(f"{full_key}.$type", value["$type"])
                else:
                    # Recurse into nested group
                    self._register_primitive_tokens(value, full_key)

    def parse_token_entry(self, entry: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parse a single token entry in DTCG format.

        Expected format:
        {
            "$value": "#6366f1",
            "$type": "color"
        }

        Returns:
            Parsed entry with resolved alias if present
        """
        result = {}

        if "$value" in entry:
            result["value"] = entry["$value"]
        if "$type" in entry:
            result["type"] = entry["$type"]
        if "$description" in entry:
            result["description"] = entry["$description"]

        return result

    def flatten_tokens(self, tokens: Dict[str, Any], prefix: str = "") -> Dict[str, Any]:
        """
        Flatten nested token dict into dot-notation paths.

        Args:
            tokens: Nested token dict
            prefix: Current prefix for recursion

        Returns:
            Flat dict with dot-notation keys
        """
        result = {}

        for key, value in tokens.items():
            full_key = f"{prefix}.{key}" if prefix else key

            if isinstance(value, dict):
                if "$value" in value:
                    # This is a primitive token
                    result[full_key] = value["$value"]
                else:
                    # Recurse
                    result.update(self.flatten_tokens(value, full_key))
            else:
                result[full_key] = value

        return result

    def generate_css_variables(self, tokens: Dict[str, Any]) -> str:
        """
        Generate CSS custom properties from tokens.

        Args:
            tokens: Resolved token dict

        Returns:
            CSS string with --token-name: value;
        """
        lines = [":root {"]
        flat = self.flatten_tokens(tokens)

        for path, value in sorted(flat.items()):
            # Convert path to CSS variable name
            var_name = "--" + path.lower().replace(".", "-")
            # Handle colors - convert to rgb if hex
            if isinstance(value, str) and value.startswith("#"):
                value = self._hex_to_rgb_css(value)
            lines.append(f"  {var_name}: {value};")

        lines.append("}")
        return "\n".join(lines)

    @staticmethod
    def _hex_to_rgb_css(hex_color: str) -> str:
        """Convert hex color to CSS rgb() format."""
        hex_color = hex_color.lstrip("#")
        if len(hex_color) == 3:
            hex_color = "".join(c + c for c in hex_color)
        if len(hex_color) != 6:
            return hex_color
        r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
        return f"rgb({r}, {g}, {b})"