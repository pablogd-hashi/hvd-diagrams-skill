# hvd-diagram skill

Draws HashiCorp HVD/HVP-style figures as Figma-ready SVG and editable draw.io files, light and dark, from one YAML spec. Claude reads the document section, drafts the spec, builds, checks the layout, looks at the preview, and fixes it.

## Install

Install with APM from the repository root README. Without APM, copy this folder to `~/.claude/skills/hvd-diagram/`, or on claude.ai upload it as a zip under Settings > Capabilities > Skills.

Runtime dependencies: `brew install pyyaml` (or `python3 -m pip install pyyaml`). Optional, for PNG previews: `npm i -g playwright && npx playwright install chromium`.

## Use

```
/hvd-diagram [figma|drawio|both] [light|dark|both] <document and section, or a brief>
```

```
/hvd-diagram both ~/hvp/govern.md "Validated architecture"
/hvd-diagram drawio light
  figure: Figure 2, Nomad workloads read secrets from Vault
  doc: ~/hvp/nomad-vault.md, section "Workload identity", steps 1-6
  products: Nomad, Vault, PostgreSQL
```

Output, next to the document in `diagrams/` unless you say otherwise:

| File | Use |
|---|---|
| `<stem>.svg`, `<stem>-dark.svg` | Drag into Figma. Live text, named layers. |
| `<stem>.drawio`, `<stem>-dark.drawio` | Open in draw.io. Native shapes, attached edges. |
| `<stem>.png`, `<stem>-dark.png` | 2x previews for review. |
| `<stem>.yaml` | The spec. Edit and rebuild, until someone edits the figure in Figma or draw.io. |

## Layout

```text
hvd-diagram/
├── SKILL.md                 instructions Claude follows
├── README.md                this file
├── reference/
│   ├── style.md             content rules, vocabulary, icon map, palette, self-review checklist
│   ├── spec.md              element parameters, anchor math, grid, commands, warning fixes
│   └── import.md            Figma and draw.io import, troubleshooting
├── examples/                YAML spec + rendered PNG for the four approved Terraform AI HVP figures, plus a Nomad/Vault dry run
├── scripts/
│   ├── hvd_diagram.py       CLI: build, check, icons
│   ├── hvd/core.py          palette, text metrics, icons, element geometry -> scene
│   ├── hvd/svg.py           scene -> Figma-safe SVG
│   ├── hvd/drawio.py        scene -> .drawio XML
│   ├── hvd/lint.py          layout lint, Figma safety check, draw.io check
│   ├── hvd/icons.json       all 676 Flight icons at 24 px (@hashicorp/flight-icons 5.3.0)
│   ├── hvd/metrics.json     Inter and JetBrains Mono advance widths and kerning
│   ├── render_png.js        SVG -> PNG previews (Playwright)
│   └── preview_drawio.js    optional .drawio -> PNG through mxGraph
└── assets/LICENSE-flight-icons.md   MPL-2.0
```

## How it works

```text
 document section ──► Claude drafts inventory ──► spec.yaml
                                                     │
                                         core.build(spec, theme)
                                                     │
                                        scene (Group, Rect, Text, Line, Icon, Edge)
                                 ┌───────────────────┼─────────────────────┐
                              svg.py             drawio.py              lint.py
                                 │                   │                     │
                       <stem>[-dark].svg   <stem>[-dark].drawio   layout warnings,
                                 │                                 Figma/draw.io checks
                          render_png.js ──► PNG ──► Claude reviews against style.md
```

All geometry is in `core.py`. The two writers only translate primitives, so the Figma and draw.io outputs carry the same shapes, coordinates and labels. `lint.py` fails the build if the draw.io labels differ from the SVG labels.

## Verification (2026-11-26)

- The four approved figures, rebuilt from `examples/`, match the approved PNGs to within 0.003% of pixels (antialiasing).
- All eight SVGs pass the Figma check: no filter, mask, marker, style, gradient, tspan, text-anchor or letter-spacing; every shape in a named group.
- The draw.io files were rendered with mxGraph 4.2.2 (the library draw.io is built on) and checked by eye. They were not opened in the draw.io desktop app.
- A new Nomad/Vault figure was drawn from a brief with zero layout warnings.

## Known limits

- HCP Terraform is the only product with a colored zone. Other products are monochrome tiles and container icons.
- No auto-layout. Coordinates are placed by hand, by Claude or by you.
- draw.io has no medium weight, so Inter Medium shows as Regular there.
- The dark terminal-outcome box is black on a near-black background, as in the approved figures. Change `black` in the dark palette in `core.py` if that reads poorly.
