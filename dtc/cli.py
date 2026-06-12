"""CLI for design-to-component."""

from __future__ import annotations

import json
import os
import sys
import time
import webbrowser
from pathlib import Path
from typing import Optional

import click

from dtc import __version__
from dtc.figma.client import FigmaClient, FigmaAuthError, FigmaAPIError
from dtc.figma.parser import FigmaParser
from dtc.tokens.loader import TokenLoader, TokenLoaderError
from dtc.generator.context import build_context, GenerationContext
from dtc.generator.react import ReactGenerator
from dtc.generator.vue import VueGenerator


# Config file location
CONFIG_DIR = Path.home() / ".dtc"
CONFIG_FILE = CONFIG_DIR / "config.json"
CREDENTIALS_FILE = CONFIG_DIR / "credentials"


def load_config() -> dict:
    """Load configuration from config file."""
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            pass
    return {}


def save_config(config: dict) -> None:
    """Save configuration to config file."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)


def load_credentials() -> dict:
    """Load credentials from credentials file."""
    if CREDENTIALS_FILE.exists():
        try:
            with open(CREDENTIALS_FILE, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            pass
    return {}


def get_figma_token() -> Optional[str]:
    """Get Figma access token from env or credentials file."""
    token = os.environ.get("FIGMA_ACCESS_TOKEN")
    if token:
        return token

    creds = load_credentials()
    return creds.get("figma_access_token")


@click.group()
@click.version_option(version=__version__)
def cli() -> None:
    """Design-to-component: Figma API to React/Vue component generator.

    Bridge the design-to-code handoff gap with production-ready components.
    """
    pass


@cli.command()
@click.option("--dir", "project_dir", default=".", help="Project directory")
@click.option("--force", is_flag=True, help="Force overwrite existing config")
def init(project_dir: str, force: bool) -> None:
    """Initialize a new design-to-component project.

    Creates a configuration file with default settings.
    """
    dir_path = Path(project_dir).resolve()

    config = {
        "version": __version__,
        "project_dir": str(dir_path),
        "output_dir": str(dir_path / "src" / "components"),
        "tokens_dir": str(dir_path / "src" / "tokens"),
        "default_framework": "react",
    }

    # Check if config already exists
    if not force and CONFIG_FILE.exists():
        click.echo(f"Config already exists at {CONFIG_FILE}. Use --force to overwrite.")
        return

    save_config(config)
    click.echo(f"Initialized design-to-component project at {dir_path}")
    click.echo(f"Config saved to {CONFIG_FILE}")


@cli.command()
@click.option("--figma", "file_id", required=True, help="Figma file ID or URL")
@click.option("--token", "access_token", help="Figma access token (or set FIGMA_ACCESS_TOKEN env)")
@click.option("--output", "-o", "output_file", help="Output file for imported data")
@click.option("--nodes", multiple=True, help="Specific node IDs to import")
def import_figma(file_id: str, access_token: Optional[str], output_file: Optional[str], nodes: list) -> None:
    """Import components from Figma.

    Example:
        dtc import --figma abc123 --token xyz
    """
    # Clean file_id (handle URL format)
    if "figma.com" in file_id:
        # Extract file key from URL
        import re
        match = re.search(r"/file/([^/]+)", file_id)
        if match:
            file_id = match.group(1)
        else:
            click.echo("Error: Could not parse Figma file URL", err=True)
            sys.exit(1)

    # Get access token
    token = access_token or get_figma_token()
    if not token:
        click.echo("Error: Figma access token required. Set FIGMA_ACCESS_TOKEN env or use --token", err=True)
        sys.exit(1)

    try:
        click.echo(f"Connecting to Figma file: {file_id}")
        client = FigmaClient(access_token=token)
        file_data = client.get_file(file_id)

        click.echo(f"File: {file_data.name}")
        click.echo(f"Components: {len(file_data.components)}")
        click.echo(f"Styles: {len(file_data.styles)}")

        # Parse the file
        parser = FigmaParser()
        parsed_nodes = parser.parse_file({
            "document": file_data.document,
            "components": file_data.components,
            "styles": file_data.styles,
        })

        # Find components and frames
        components = parser.find_components(parsed_nodes)
        frames = parser.find_frames(parsed_nodes)

        click.echo(f"Found {len(components)} components")
        click.echo(f"Found {len(frames)} frames")

        # Output data
        result = {
            "file_name": file_data.name,
            "components": [
                parser.extract_component_def(node) for node in components
            ],
            "frames": [
                parser.extract_component_def(node) for node in frames
            ],
        }

        if output_file:
            output_path = Path(output_file)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "w") as f:
                json.dump(result, f, indent=2)
            click.echo(f"Imported data saved to {output_path}")
        else:
            click.echo(json.dumps(result, indent=2))

    except FigmaAuthError as e:
        click.echo(f"Authentication error: {e}", err=True)
        sys.exit(1)
    except FigmaAPIError as e:
        click.echo(f"Figma API error: {e}", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option("--input", "input_file", required=True, help="Token file (JSON or YAML)")
@click.option("--output", "-o", "output_file", help="Output file for CSS variables")
@click.option("--resolve", is_flag=True, default=True, help="Resolve token aliases")
def tokens(input_file: str, output_file: Optional[str], resolve: bool) -> None:
    """Parse and resolve design token files.

    Supports Design Token Community Group format (JSON or YAML).

    Example:
        dtc tokens --input tokens.json --output tokens.css
    """
    loader = TokenLoader()

    try:
        click.echo(f"Loading tokens from {input_file}")
        tokens_data = loader.load_file(input_file)

        if resolve:
            click.echo("Resolving token aliases...")
            resolved = loader.resolve_tokens(tokens_data)
        else:
            resolved = tokens_data

        # Generate CSS variables
        css_output = loader.generate_css_variables(resolved)

        if output_file:
            output_path = Path(output_file)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "w") as f:
                f.write(css_output)
            click.echo(f"CSS variables saved to {output_path}")
        else:
            click.echo(css_output)

        # Show flat token list
        flat = loader.flatten_tokens(resolved)
        click.echo(f"\nLoaded {len(flat)} tokens:")
        for path, value in list(flat.items())[:10]:
            click.echo(f"  {path}: {value}")
        if len(flat) > 10:
            click.echo(f"  ... and {len(flat) - 10} more")

    except TokenLoaderError as e:
        click.echo(f"Error loading tokens: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option("--component", "component_name", required=True, help="Component name (e.g., Button, Input)")
@click.option("--framework", "-f", type=click.Choice(["react", "vue"]), default="react", help="Target framework")
@click.option("--output", "-o", "output_dir", help="Output directory")
@click.option("--generate-stories", is_flag=True, help="Generate Storybook stories (React only)")
@click.option("--generate-test", is_flag=True, help="Generate test file")
@click.option("--overwrite", is_flag=True, help="Overwrite existing files")
def generate(
    component_name: str,
    framework: str,
    output_dir: Optional[str],
    generate_stories: bool,
    generate_test: bool,
    overwrite: bool,
) -> None:
    """Generate a component from design tokens or templates.

    Example:
        dtc generate --component Button --framework react
    """
    config = load_config()
    out_dir = Path(output_dir or config.get("output_dir", "src/components"))
    out_dir.mkdir(parents=True, exist_ok=True)

    component_dir = out_dir / component_name
    component_dir.mkdir(parents=True, exist_ok=True)

    # Build generation context
    ctx = build_context(component_name, framework)

    try:
        if framework == "react":
            generator = ReactGenerator()
            ext = "tsx"

            # Generate component
            component_path = component_dir / f"{component_name}.{ext}"
            generator.generate_to_file(ctx, component_path, overwrite=overwrite)
            click.echo(f"Generated React component: {component_path}")

            # Generate index
            generator.generate_index(component_name, component_dir)
            click.echo(f"Generated index: {component_dir / 'index.ts'}")

            # Generate stories
            if generate_stories:
                generator.generate_stories(ctx, component_dir)
                click.echo(f"Generated stories: {component_dir / f'{component_name}.stories.tsx'}")

            # Generate test
            if generate_test:
                generator.generate_test(ctx, component_dir)
                click.echo(f"Generated test: {component_dir / f'{component_name}.test.tsx'}")

        else:  # vue
            generator = VueGenerator()

            # Generate component
            component_path = component_dir / f"{component_name}.vue"
            generator.generate_to_file(ctx, component_path, overwrite=overwrite)
            click.echo(f"Generated Vue component: {component_path}")

            # Generate index
            generator.generate_index(component_name, component_dir)
            click.echo(f"Generated index: {component_dir / 'index.ts'}")

        click.echo(f"\nComponent generated in: {component_dir}")

    except FileExistsError as e:
        click.echo(f"Error: {e}. Use --overwrite to replace existing files.", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"Error generating component: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option("--figma", "file_id", required=True, help="Figma file ID or URL")
@click.option("--token", "access_token", help="Figma access token")
@click.option("--component", "component_name", help="Specific component name to watch")
@click.option("--poll-interval", type=int, default=30, help="Poll interval in seconds")
@click.option("--output", "-o", "output_dir", help="Output directory")
def watch(
    file_id: str,
    access_token: Optional[str],
    component_name: Optional[str],
    poll_interval: int,
    output_dir: Optional[str],
) -> None:
    """Watch Figma file and regenerate components on changes.

    This command polls the Figma API at the specified interval and
    regenerates components when changes are detected.

    Example:
        dtc watch --figma abc123 --poll-interval 60
    """
    # Clean file_id
    if "figma.com" in file_id:
        import re
        match = re.search(r"/file/([^/]+)", file_id)
        if match:
            file_id = match.group(1)

    token = access_token or get_figma_token()
    if not token:
        click.echo("Error: Figma access token required", err=True)
        sys.exit(1)

    config = load_config()
    out_dir = Path(output_dir or config.get("output_dir", "src/components"))

    click.echo(f"Watching Figma file: {file_id}")
    click.echo(f"Poll interval: {poll_interval}s")
    click.echo(f"Output directory: {out_dir}")
    click.echo("\nPress Ctrl+C to stop watching.\n")

    last_modified = None

    try:
        client = FigmaClient(access_token=token)

        while True:
            try:
                file_data = client.get_file(file_id)
                current_modified = file_data.document.get("lastModified")

                if last_modified and current_modified != last_modified:
                    click.echo(f"\nChange detected at {time.strftime('%H:%M:%S')}")

                    # Parse and regenerate
                    parser = FigmaParser()
                    parsed_nodes = parser.parse_file({
                        "document": file_data.document,
                        "components": file_data.components,
                        "styles": file_data.styles,
                    })

                    components = parser.find_components(parsed_nodes)

                    for node in components:
                        if component_name and node.name != component_name:
                            continue

                        # Build context and generate
                        node_name = parser._clean_name(node.name)
                        ctx = build_context(node_name, "react")

                        generator = ReactGenerator()
                        component_dir = out_dir / node_name
                        component_dir.mkdir(parents=True, exist_ok=True)

                        try:
                            generator.generate_to_file(ctx, component_dir / f"{node_name}.tsx")
                            click.echo(f"  Regenerated: {node_name}")
                        except FileExistsError:
                            pass  # Skip if exists

                    last_modified = current_modified

                elif not last_modified:
                    last_modified = current_modified
                    click.echo(f"Watching for changes... (last modified: {last_modified})")

                time.sleep(poll_interval)

            except FigmaAPIError as e:
                click.echo(f"API error: {e}. Retrying in {poll_interval}s...", err=True)
                time.sleep(poll_interval)

    except KeyboardInterrupt:
        click.echo("\n\nStopped watching.")


# Entry point
if __name__ == "__main__":
    cli()