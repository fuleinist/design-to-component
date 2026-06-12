"""Figma API client."""

from __future__ import annotations
import os
import requests
from dataclasses import dataclass
from typing import Any, Dict, List, Optional


Figma_API_Base = "https://api.figma.com/v1"


class FigmaAuthError(Exception):
    """Raised when Figma authentication fails."""
    pass


class FigmaAPIError(Exception):
    """Raised when Figma API returns an error."""
    pass


@dataclass
class FigmaFileResponse:
    """Response from Figma file API."""
    name: str
    document: Dict[str, Any]
    components: Dict[str, Any]
    styles: Dict[str, Any]
    schema_version: int


class FigmaClient:
    """Client for Figma REST API."""

    def __init__(self, access_token: Optional[str] = None) -> None:
        """
        Initialize Figma client.

        Args:
            access_token: Figma personal access token. If not provided,
                         reads from FIGMA_ACCESS_TOKEN env var or ~/.dtc/credentials
        """
        self.access_token = access_token or self._load_token()
        if not self.access_token:
            raise FigmaAuthError(
                "Figma access token required. Set FIGMA_ACCESS_TOKEN env var "
                "or store in ~/.dtc/credentials"
            )
        self.session = requests.Session()
        self.session.headers.update({
            "X-Figma-Token": self.access_token,
        })

    def _load_token(self) -> Optional[str]:
        """Load token from environment or credentials file."""
        # Check env var first
        token = os.environ.get("FIGMA_ACCESS_TOKEN")
        if token:
            return token

        # Check credentials file
        creds_path = os.path.expanduser("~/.dtc/credentials")
        if os.path.exists(creds_path):
            try:
                with open(creds_path, "r") as f:
                    import json
                    creds = json.load(f)
                    return creds.get("figma_access_token")
            except (json.JSONDecodeError, IOError):
                pass
        return None

    def _request(self, method: str, path: str, **kwargs) -> Dict[str, Any]:
        """Make an authenticated request to Figma API."""
        url = f"{Figma_API_Base}{path}"
        response = self.session.request(method, url, **kwargs)

        if response.status_code == 403:
            raise FigmaAuthError("Figma authentication failed. Check your access token.")
        if response.status_code != 200:
            raise FigmaAPIError(f"Figma API error {response.status_code}: {response.text}")

        return response.json()

    def get_file(self, file_key: str, depth: int = 50) -> FigmaFileResponse:
        """
        Fetch a Figma file.

        Args:
            file_key: The Figma file key (from file URL)
            depth: How deep to traverse the document tree (default 50)

        Returns:
            FigmaFileResponse with document, components, and styles
        """
        data = self._request(
            "GET",
            f"/files/{file_key}",
            params={"depth": depth},
        )
        return FigmaFileResponse(
            name=data.get("name", ""),
            document=data.get("document", {}),
            components=data.get("components", {}),
            styles=data.get("styles", {}),
            schema_version=data.get("schemaVersion", 0),
        )

    def get_file_nodes(
        self,
        file_key: str,
        node_ids: List[str],
        depth: int = 3,
    ) -> Dict[str, Any]:
        """
        Fetch specific nodes from a Figma file.

        Args:
            file_key: The Figma file key
            node_ids: List of node IDs to fetch (format: "NODE_ID:VERSION")
            depth: Traversal depth

        Returns:
            Dict with nodes data
        """
        ids_param = ",".join(node_ids)
        data = self._request(
            "GET",
            f"/files/{file_key}/nodes",
            params={
                "ids": ids_param,
                "depth": depth,
            },
        )
        return data

    def get_images(
        self,
        file_key: str,
        node_ids: List[str],
        format: str = "png",
        scale: float = 2.0,
    ) -> Dict[str, Any]:
        """
        Export images for specific nodes.

        Args:
            file_key: The Figma file key
            node_ids: List of node IDs to export
            format: Image format (png, svg, jpg)
            scale: Export scale (0.5, 1, 2, 3, 4)

        Returns:
            Dict with image URLs
        """
        ids_param = ",".join(node_ids)
        data = self._request(
            "GET",
            f"/images/{file_key}",
            params={
                "ids": ids_param,
                "format": format,
                "scale": scale,
            },
        )
        return data

    def get_team_components(self, team_id: str, page_size: int = 100) -> Dict[str, Any]:
        """
        Fetch all components in a team library.

        Args:
            team_id: The Figma team ID
            page_size: Number of results per page

        Returns:
            Dict with paginated components
        """
        data = self._request(
            "GET",
            f"/teams/{team_id}/components",
            params={"page_size": page_size},
        )
        return data

    def get_file_components(self, file_key: str) -> Dict[str, Any]:
        """
        Fetch components from a specific file.

        Args:
            file_key: The Figma file key

        Returns:
            Dict with components from the file
        """
        data = self._request("GET", f"/files/{file_key}/components")
        return data

    def get_styles(self, file_key: str) -> Dict[str, Any]:
        """
        Fetch styles from a specific file.

        Args:
            file_key: The Figma file key

        Returns:
            Dict with styles from the file
        """
        data = self._request("GET", f"/files/{file_key}/styles")
        return data