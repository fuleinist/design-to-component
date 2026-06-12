"""Token alias resolution."""

from __future__ import annotations
import re
from typing import Any, Dict, Optional, Set


class TokenResolutionError(Exception):
    """Raised when token resolution fails."""
    pass


class TokenResolver:
    """
    Resolves design token aliases to concrete values.

    Supports the Design Token Community Group format where tokens
    can reference other tokens via aliases like {$color.primary.500}
    """

    ALIAS_PATTERN = re.compile(r"^\{(.+)\}$")

    def __init__(self) -> None:
        self._tokens: Dict[str, Any] = {}
        self._resolution_order: list[str] = []

    def register(self, path: str, value: Any) -> None:
        """
        Register a token value.

        Args:
            path: Dot-notation path, e.g. "color.primary.500"
            value: The resolved token value
        """
        self._tokens[path] = value
        if path not in self._resolution_order:
            self._resolution_order.append(path)

    def register_dict(self, token_dict: Dict[str, Any], prefix: str = "") -> None:
        """
        Register multiple tokens from a flat dict.

        Args:
            token_dict: Dict mapping paths to values
            prefix: Optional prefix to prepend to paths
        """
        for path, value in token_dict.items():
            full_path = f"{prefix}.{path}" if prefix else path
            self.register(full_path, value)

    def resolve(self, path: str, seen: Optional[Set[str]] = None) -> Any:
        """
        Resolve a token path to its concrete value.

        Args:
            path: Token path (with or without braces)
            seen: Set of already-seen paths (for cycle detection)

        Returns:
            The resolved token value

        Raises:
            TokenResolutionError: If the token cannot be resolved
        """
        if seen is None:
            seen = set()

        # Strip braces if present
        clean_path = self._strip_braces(path)

        # Cycle detection
        if clean_path in seen:
            raise TokenResolutionError(f"Circular reference detected for token: {clean_path}")
        seen.add(clean_path)

        # Check if we have this token
        if clean_path not in self._tokens:
            # Try to find it with a shorter path
            parts = clean_path.split(".")
            for i in range(len(parts) - 1, 0, -1):
                short_path = ".".join(parts[i:])
                if short_path in self._tokens:
                    clean_path = short_path
                    break
            else:
                raise TokenResolutionError(f"Token not found: {path}")

        value = self._tokens[clean_path]

        # Handle nested alias
        if isinstance(value, str):
            match = self.ALIAS_PATTERN.match(value)
            if match:
                return self.resolve(match.group(1), seen)

        return value

    def resolve_dict(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Recursively resolve all token aliases in a dict.

        Args:
            data: Dict that may contain token references

        Returns:
            New dict with all aliases resolved
        """
        result = {}
        for key, value in data.items():
            if isinstance(value, dict):
                result[key] = self.resolve_dict(value)
            elif isinstance(value, list):
                result[key] = [
                    self.resolve(item, set()) if isinstance(item, str) and self.ALIAS_PATTERN.match(item) else item
                    for item in value
                ]
            elif isinstance(value, str):
                if self.ALIAS_PATTERN.match(value):
                    result[key] = self.resolve(value, set())
                else:
                    result[key] = value
            else:
                result[key] = value
        return result

    def has(self, path: str) -> bool:
        """Check if a token path can be resolved."""
        try:
            self.resolve(path)
            return True
        except TokenResolutionError:
            return False

    def get(self, path: str, default: Any = None) -> Any:
        """Get a token value with a default if not found."""
        try:
            return self.resolve(path)
        except TokenResolutionError:
            return default

    def _strip_braces(self, path: str) -> str:
        """Remove braces from a token path."""
        match = self.ALIAS_PATTERN.match(path)
        if match:
            return match.group(1)
        return path

    @property
    def tokens(self) -> Dict[str, Any]:
        """Return all registered tokens."""
        return dict(self._tokens)