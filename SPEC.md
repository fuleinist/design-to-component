# design-to-component — SPEC.md

## 1. Concept & Vision

An AI pipeline that bridges the design-to-code handoff gap. It accepts Figma API data or design token files, understands the *intent* behind spacing, typography, and color choices, and emits production-ready React/Vue components with proper semantic HTML, accessible attributes, and CSS that respects the design system — not just visual approximation.

The output feels like a senior frontend developer wrote it: named tokens, consistent spacing, semantic structure, accessibility built in.

## 2. Design Language

### Color Semantics
- **Background**: `#f8fafc` (slate-50)
- **Surface**: `#ffffff`
- **Border**: `#e2e8f0` (slate-200)
- **Text Primary**: `#0f172a` (slate-900)
- **Text Secondary**: `#64748b` (slate-500)
- **Accent**: `#6366f1` (indigo-500)
- **Success**: `#22c55e`
- **Warning**: `#f59e0b`
- **Danger**: `#ef4444`

### Typography Scale (8pt grid)
- **xs**: 12px / 16px line-height
- **sm**: 14px / 20px
- **base**: 16px / 24px
- **lg**: 18px / 28px
- **xl**: 20px / 28px
- **2xl**: 24px / 32px
- **3xl**: 30px / 36px
- **4xl**: 36px / 40px

### Spacing System (4pt base)
- Tokens: `4, 8, 12, 16, 20, 24, 32, 40, 48, 64, 80, 96`

### Motion
- Duration: 150ms (micro), 250ms (standard), 400ms (emphasis)
- Easing: `cubic-bezier(0.4, 0, 0.2, 1)` (standard), `cubic-bezier(0, 0, 0.2, 1)` (enter), `cubic-bezier(0.4, 0, 1, 1)` (exit)

## 3. Features & Interactions

### Core Features

1. **Figma API Import**
   - Authenticate with Figma personal access token
   - Fetch frames, components, and their styles
   - Parse fill colors, typography, spacing, effects
   - Map Figma variables to design tokens

2. **Design Token Parser**
   - Accept JSON/YAML token files (Design Token Community Group format)
   - Parse color, spacing, typography, shadow, border-radius tokens
   - Resolve token aliases (e.g., `color.primary.500` → `#6366f1`)

3. **Component Generator**
   - Input: Figma node data OR design tokens + component name
   - Output: React (.jsx/.tsx) or Vue (.vue) component
   - Semantic HTML structure (not div soup)
   - CSS-in-JS (styled-components for React, `<style>` scoped for Vue)
   - Accessibility: ARIA roles, keyboard nav, focus management
   - Props API with TypeScript types

4. **CLI Interface**
   - `dtc init` — initialize project with config
   - `dtc import --figma <file-id>` — import from Figma
   - `dtc tokens --input <file>` — parse token file
   - `dtc generate --component <name> [--framework react|vue]` — generate component
   - `dtc watch --figma <file-id>` — watch and regenerate on Figma changes

### Output Structure
```
src/
  components/
    Button/
      Button.tsx
      Button.test.tsx
      Button.stories.tsx  (if React)
      index.ts
  tokens/
    colors.css
    spacing.css
    typography.css
```

## 4. Component Inventory

### Button
- Variants: `primary`, `secondary`, `ghost`, `danger`
- Sizes: `sm` (32px), `md` (40px), `lg` (48px)
- States: default, hover, active, focus, disabled, loading
- Slots: leading icon, trailing icon, text

### Input
- Types: text, email, password, search
- States: default, focus, error, disabled
- Variants: outlined, filled

### Card
- Slots: header, body, footer
- Variants: elevated, outlined

### Typography Components
- `Text`: paragraph with size, weight, color variants
- `Heading`: h1-h6 with size scale
- `Code`: inline code with syntax highlighting hint

## 5. Technical Approach

### Stack
- **Language**: Python 3.11+
- **CLI Framework**: Click
- **Figma API**: requests + Figma REST API
- **Code Gen**: Jinja2 templates
- **Token Parsing**: pyyaml + custom resolver
- **Testing**: pytest

### Architecture
```
dtc/
  __init__.py
  cli.py              # Click CLI entrypoint
  figma/
    __init__.py
    client.py         # Figma API client
    parser.py        # Parse Figma node → intermediate representation
  tokens/
    __init__.py
    loader.py        # Load and resolve design tokens
    resolver.py      # Token alias resolution
  generator/
    __init__.py
    context.py       # Build context for code gen
    react.py         # React component generator
    vue.py           # Vue component generator
  templates/
    react_component.j2
    vue_component.j2
  models/
    __init__.py
    design_token.py
    component.py
```

### Key Design Decisions
- Tokens are resolved at load time, not at render time
- Generated components are idempotent — re-running produces same output
- No runtime dependencies beyond React/Vue — all styles are static CSS-in-JS
- Figma personal access token stored in `~/.dtc/credentials` (0600 permissions)
