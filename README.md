# design-to-component

An AI pipeline that bridges the design-to-code handoff gap. It accepts Figma API data or design token files, understands the intent behind spacing, typography, and color choices, and emits production-ready React/Vue components.

## Installation

```bash
pip install -e .
```

## CLI Commands

- `dtc init` — Initialize project with config
- `dtc import --figma <file-id>` — Import from Figma
- `dtc tokens --input <file>` — Parse token file
- `dtc generate --component <name> [--framework react|vue]` — Generate component
- `dtc watch --figma <file-id>` — Watch and regenerate on Figma changes

## Quick Start

```bash
# Initialize project
dtc init

# Import from Figma
dtc import --figma FILE_ID --token YOUR_FIGMA_TOKEN

# Generate a component
dtc generate --component Button --framework react

# Watch for Figma changes
dtc watch --figma FILE_ID
```

## Architecture

```
dtc/
  cli.py           # Click CLI entrypoint
  figma/           # Figma API client & parser
  tokens/          # Design token loader & resolver
  generator/       # React & Vue component generators
  models/          # Data models
  templates/       # Jinja2 templates
```