"""Design token data models."""

from __future__ import annotations
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Union


@dataclass
class DesignToken:
    """A single design token with optional alias resolution."""

    name: str
    value: Any
    token_type: str  # color, spacing, typography, shadow, border-radius
    description: Optional[str] = None
    alias: Optional[str] = None  # e.g. "color.primary.500"
    resolved: bool = False
    resolved_value: Any = None

    @property
    def resolved_value(self) -> Any:
        """Return resolved value if available, otherwise raw value."""
        if self.resolved and self._resolved_value is not None:
            return self._resolved_value
        return self.value

    @resolved_value.setter
    def resolved_value(self, val: Any) -> None:
        self._resolved_value = val

    def resolve(self, resolver: "TokenResolver") -> "DesignToken":
        """Resolve this token's alias using a resolver."""
        if self.alias and not self.resolved:
            self._resolved_value = resolver.resolve(self.alias)
            self.resolved = True
        return self


@dataclass
class DesignTokenSet:
    """A collection of design tokens."""

    name: str
    tokens: Dict[str, DesignToken] = field(default_factory=dict)

    def add_token(self, token: DesignToken) -> None:
        self.tokens[token.name] = token

    def get_token(self, name: str) -> Optional[DesignToken]:
        return self.tokens.get(name)

    def resolve_all(self, resolver: "TokenResolver") -> "DesignTokenSet":
        """Resolve all tokens with aliases."""
        for token in self.tokens.values():
            token.resolve(resolver)
        return self


class TokenResolver:
    """Resolves token aliases to concrete values."""

    def __init__(self) -> None:
        self._tokens: Dict[str, Any] = {}
        self._token_objs: Dict[str, DesignToken] = {}

    def register(self, token: DesignToken) -> None:
        """Register a token for resolution."""
        key = token.name
        self._token_objs[key] = token
        # Store by path segments for alias resolution
        self._tokens[key] = token.value
        # Also register by short name if it contains dots
        parts = key.split(".")
        if len(parts) >= 2:
            short = ".".join(parts[-2:])
            self._tokens[short] = token.value

    def register_value(self, path: str, value: Any) -> None:
        """Register a raw value directly."""
        self._tokens[path] = value
        parts = path.split(".")
        if len(parts) >= 2:
            short = ".".join(parts[-2:])
            self._tokens[short] = value

    def resolve(self, alias: str) -> Any:
        """Resolve an alias to its value."""
        # Try exact match first
        if alias in self._tokens:
            val = self._tokens[alias]
            # If the value is itself an alias, resolve recursively
            if isinstance(val, str) and val.startswith("{") and val.endswith("}"):
                return self.resolve(val[1:-1])
            return val

        # Try without prefix (e.g., "color.primary.500" -> "primary.500")
        parts = alias.split(".")
        if len(parts) > 1:
            short = ".".join(parts[1:])
            if short in self._tokens:
                val = self._tokens[short]
                if isinstance(val, str) and val.startswith("{") and val.endswith("}"):
                    return self.resolve(val[1:-1])
                return val

        # Handle {path} format
        if alias.startswith("{") and alias.endswith("}"):
            return self.resolve(alias[1:-1])

        raise KeyError(f"Cannot resolve token alias: {alias}")

    def has(self, alias: str) -> bool:
        """Check if an alias can be resolved."""
        try:
            self.resolve(alias)
            return True
        except KeyError:
            return False