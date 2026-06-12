"""Pytest configuration and fixtures."""

import pytest
import sys
from pathlib import Path

# Add the project root to the Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


@pytest.fixture
def sample_figma_node():
    """Sample Figma node data for testing."""
    return {
        "id": "1:2",
        "name": "Button",
        "type": "FRAME",
        "absoluteBoundingBox": {
            "x": 0,
            "y": 0,
            "width": 100,
            "height": 40,
        },
        "fills": [
            {
                "type": "SOLID",
                "color": {"r": 0.39, "g": 0.4, "b": 0.95, "a": 1},
                "visible": True,
            }
        ],
        "cornerRadius": 6,
        "layoutMode": "HORIZONTAL",
        "paddingLeft": 16,
        "paddingRight": 16,
    }


@pytest.fixture
def sample_token_data():
    """Sample design token data for testing."""
    return {
        "color": {
            "primary": {
                "$value": "#6366f1",
                "$type": "color",
            },
            "secondary": {
                "$value": "#64748b",
                "$type": "color",
            },
        },
        "spacing": {
            "xs": {"$value": "4px", "$type": "dimension"},
            "sm": {"$value": "8px", "$type": "dimension"},
            "md": {"$value": "16px", "$type": "dimension"},
        },
        "typography": {
            "fontSize": {
                "sm": {"$value": "12px", "$type": "dimension"},
                "base": {"$value": "16px", "$type": "dimension"},
            }
        }
    }