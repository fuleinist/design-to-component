"""React component generator."""

from __future__ import annotations
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import jinja2

from dtc.generator.context import GenerationContext


class ReactGenerator:
    """Generate React components with TypeScript and styled-components."""

    def __init__(self, template_dir: Optional[Union[str, Path]] = None) -> None:
        """
        Initialize the React generator.

        Args:
            template_dir: Path to Jinja2 templates directory
        """
        if template_dir is None:
            template_dir = Path(__file__).parent.parent / "templates"
        self.template_dir = Path(template_dir)

        self.env = jinja2.Environment(
            loader=jinja2.FileSystemLoader(str(self.template_dir)),
            trim_blocks=True,
            lstrip_blocks=True,
        )

    def generate(self, context: GenerationContext) -> str:
        """
        Generate a React component.

        Args:
            context: Generation context with component data

        Returns:
            Generated component source code as string
        """
        template = self.env.get_template("react_component.j2")
        return template.render(**context.to_dict())

    def generate_to_file(
        self,
        context: GenerationContext,
        output_path: Union[str, Path],
        overwrite: bool = False,
    ) -> Path:
        """
        Generate a React component and write to file.

        Args:
            context: Generation context with component data
            output_path: Path to write the component
            overwrite: Whether to overwrite existing files

        Returns:
            Path to the written file

        Raises:
            FileExistsError: If file exists and overwrite is False
        """
        path = Path(output_path)
        if path.exists() and not overwrite:
            raise FileExistsError(f"File already exists: {path}")

        path.parent.mkdir(parents=True, exist_ok=True)
        content = self.generate(context)

        with open(path, "w", encoding="utf-8") as f:
            f.write(content)

        return path

    def generate_index(
        self,
        component_name: str,
        output_dir: Union[str, Path],
    ) -> Path:
        """
        Generate an index.ts file for a component.

        Args:
            component_name: Name of the component
            output_dir: Directory containing the component

        Returns:
            Path to the written index file
        """
        template = self.env.get_template("react_index.j2")
        content = template.render(component_name=component_name)

        path = Path(output_dir) / "index.ts"
        path.parent.mkdir(parents=True, exist_ok=True)

        with open(path, "w", encoding="utf-8") as f:
            f.write(content)

        return path

    def generate_stories(
        self,
        context: GenerationContext,
        output_dir: Union[str, Path],
    ) -> Path:
        """
        Generate Storybook stories for a component.

        Args:
            context: Generation context with component data
            output_dir: Directory containing the component

        Returns:
            Path to the written stories file
        """
        template = self.env.get_template("react_stories.j2")
        content = template.render(**context.to_dict())

        path = Path(output_dir) / f"{context.component_name}.stories.tsx"
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)

        return path

    def generate_test(
        self,
        context: GenerationContext,
        output_dir: Union[str, Path],
    ) -> Path:
        """
        Generate a basic test file for a component.

        Args:
            context: Generation context with component data
            output_dir: Directory containing the component

        Returns:
            Path to the written test file
        """
        template = self.env.get_template("react_test.j2")
        content = template.render(**context.to_dict())

        path = Path(output_dir) / f"{context.component_name}.test.tsx"
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)

        return path