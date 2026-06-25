"""Tests for Figma parser."""

import pytest
from dtc.figma.parser import FigmaParser, FigmaParserError


class TestFigmaParser:
    def setup_method(self):
        self.parser = FigmaParser()

    def test_parse_empty_nodes(self):
        result = self.parser.parse_nodes([])
        assert result == []

    def test_parse_node_basic(self):
        node = {
            "id": "1:2",
            "name": "Frame 1",
            "type": "FRAME",
            "visible": True,
        }

        result = self.parser.parse_node(node)
        assert result is not None
        assert result.id == "1:2"
        assert result.name == "Frame 1"
        assert result.type == "FRAME"

    def test_parse_invisible_node(self):
        node = {
            "id": "1:2",
            "name": "Hidden",
            "type": "FRAME",
            "visible": False,
        }

        result = self.parser.parse_node(node)
        assert result is None

    def test_parse_node_with_bounding_box(self):
        node = {
            "id": "1:2",
            "name": "Test Frame",
            "type": "FRAME",
            "absoluteBoundingBox": {
                "x": 100,
                "y": 200,
                "width": 300,
                "height": 150,
            },
        }

        result = self.parser.parse_node(node)
        assert result.x == 100
        assert result.y == 200
        assert result.width == 300
        assert result.height == 150

    def test_parse_node_with_fills(self):
        node = {
            "id": "1:2",
            "name": "Button",
            "type": "FRAME",
            "fills": [
                {
                    "type": "SOLID",
                    "color": {"r": 0.39, "g": 0.4, "b": 0.95, "a": 1},
                    "visible": True,
                }
            ],
        }

        result = self.parser.parse_node(node)
        assert len(result.fills) == 1
        assert result.fills[0]["type"] == "SOLID"

    def test_parse_node_with_children(self):
        node = {
            "id": "1:2",
            "name": "Parent",
            "type": "FRAME",
            "children": [
                {"id": "2:3", "name": "Child 1", "type": "RECTANGLE", "visible": True},
                {"id": "2:4", "name": "Child 2", "type": "RECTANGLE", "visible": True},
            ],
        }

        result = self.parser.parse_node(node)
        assert len(result.children) == 2
        assert result.children[0].name == "Child 1"
        assert result.children[1].name == "Child 2"

    def test_parse_text_node(self):
        node = {
            "id": "1:2",
            "name": "Label",
            "type": "TEXT",
            "characters": "Hello World",
            "style": {
                "fontSize": 16,
                "lineHeightPx": 24,
                "letterSpacing": 0.5,
                "textAlignHorizontal": "LEFT",
            },
        }

        result = self.parser.parse_node(node)
        assert result.type == "TEXT"
        assert result.characters == "Hello World"
        assert result.fontSize == 16
        assert result.lineHeight == 24
        assert result.letterSpacing == 0.5

    def test_extract_component_def_typography_uses_font_size(self):
        """Regression: extract_component_def must report fontSize from the
        Figma text style, not the (different) lineHeightPx value."""
        node = {
            "id": "1:2",
            "name": "Label",
            "type": "TEXT",
            "characters": "Hello World",
            "style": {
                "fontSize": 16,
                "lineHeightPx": 24,
                "letterSpacing": 0.5,
                "textAlignHorizontal": "LEFT",
            },
        }

        parsed = self.parser.parse_node(node)
        defn = self.parser.extract_component_def(parsed)
        assert defn["typography"]["fontSize"] == 16
        assert defn["typography"]["lineHeight"] == 24
        assert defn["typography"]["fontSize"] != defn["typography"]["lineHeight"]

    def test_parse_node_with_layout(self):
        node = {
            "id": "1:2",
            "name": "Container",
            "type": "FRAME",
            "layoutMode": "HORIZONTAL",
            "paddingLeft": 16,
            "paddingRight": 16,
            "paddingTop": 8,
            "paddingBottom": 8,
            "itemSpacing": 12,
        }

        result = self.parser.parse_node(node)
        assert result.layoutMode == "HORIZONTAL"
        assert result.paddingLeft == 16
        assert result.paddingRight == 16
        assert result.itemSpacing == 12

    def test_parse_node_with_corner_radius(self):
        node = {
            "id": "1:2",
            "name": "Rounded",
            "type": "FRAME",
            "cornerRadius": 8,
        }

        result = self.parser.parse_node(node)
        assert result.cornerRadius == 8

    def test_find_components(self):
        nodes = [
            {"id": "1:1", "name": "Component 1", "type": "COMPONENT", "visible": True},
            {"id": "1:2", "name": "Regular Frame", "type": "FRAME", "visible": True},
            {
                "id": "1:3",
                "name": "Nested",
                "type": "GROUP",
                "visible": True,
                "children": [
                    {"id": "2:1", "name": "Component 2", "type": "COMPONENT", "visible": True},
                ],
            },
        ]

        parsed = self.parser.parse_nodes(nodes)
        components = self.parser.find_components(parsed)

        assert len(components) == 2
        assert components[0].name == "Component 1"
        assert components[1].name == "Component 2"

    def test_find_frames(self):
        nodes = [
            {"id": "1:1", "name": "Frame 1", "type": "FRAME", "visible": True},
            {"id": "1:2", "name": "Component", "type": "COMPONENT", "visible": True},
            {"id": "1:3", "name": "Group", "type": "GROUP", "visible": True},
        ]

        parsed = self.parser.parse_nodes(nodes)
        frames = self.parser.find_frames(parsed)

        # find_frames returns FRAME and GROUP types
        assert len(frames) == 2
        assert frames[0].name == "Frame 1"
        assert frames[1].name == "Group"

    def test_extract_component_def(self):
        node = {
            "id": "1:2",
            "name": "Test Button",
            "type": "FRAME",
            "fills": [
                {"type": "SOLID", "color": {"r": 0, "g": 0, "b": 0, "a": 1}},
            ],
            "cornerRadius": 6,
        }

        parsed = self.parser.parse_node(node)
        defn = self.parser.extract_component_def(parsed)

        assert defn["name"] == "TestButton"
        assert len(defn["fills"]) == 1

    def test_clean_name(self):
        assert self.parser._clean_name("1: Button") == "Button"
        assert self.parser._clean_name("icon-home") == "IconHome"
        assert self.parser._clean_name("Primary Button") == "PrimaryButton"

    def test_rgba_to_css(self):
        color = {"r": 0, "g": 0, "b": 0}
        result = self.parser._rgba_to_css(color)
        assert result == "#000000"

        color_with_opacity = {"r": 0, "g": 0, "b": 0}
        result = self.parser._rgba_to_css(color_with_opacity, 0.5)
        assert result == "rgba(0,0,0,0.5)"


class TestFigmaParserFile:
    def setup_method(self):
        self.parser = FigmaParser()

    def test_parse_file(self):
        file_data = {
            "document": {
                "children": [
                    {
                        "id": "0:1",
                        "name": "Page 1",
                        "type": "CANVAS",
                        "children": [
                            {"id": "1:1", "name": "Frame 1", "type": "FRAME", "visible": True},
                        ],
                    }
                ]
            },
            "components": {},
            "styles": {},
        }

        result = self.parser.parse_file(file_data)
        assert len(result) == 1  # One canvas
        assert result[0].children[0].name == "Frame 1"