---
name: hvd-diagram
description: Draw HashiCorp HVD/HVP-style architecture and workflow figures as Figma-ready SVG and editable draw.io files, light and dark, from a document section or a short brief. Use for /hvd-diagram, or any request for an HVD, HVP, or HashiCorp-style diagram.
---

# HVD diagram

Produces figures in the approved HashiCorp Validated Design style: column headers with rules, icon tiles with short captions, a lavender HCP Terraform zone with purple workspaces and stacked pipeline cells, open-circle connectors, black numbered badges tied to the document's numbered list, dashed boundaries, and Flight icons. One YAML spec builds every output, so the Figma and draw.io versions cannot drift apart.

Everything this skill needs is next to this file:

| Path | Contents |
|---|---|
| `reference/style.md` | Content rules, layout rules, the element vocabulary, icon map, palette, self-review checklist. **Read before drafting.** |
| `reference/spec.md` | Every element's parameters, anchor math for connectors, the grid, commands, warning fixes. **Read before writing the spec.** |
| `reference/import.md` | Figma and draw.io import steps and troubleshooting, to pass on with the files. |
| `examples/*.yaml`, `examples/*.png` | The four approved figures, plus one unreviewed Nomad/Vault dry run, each with its rendered light PNG. Read the closest spec, and look at its PNG, before laying out a new figure. |
| `scripts/hvd_diagram.py` | The builder (Python 3, PyYAML). |
| `scripts/render_png.js` | PNG previews (Node + Playwright). |
| `scripts/preview_drawio.js` | Optional: render a `.drawio` file with mxGraph to check it. |

If `scripts/` is not next to this file, the skill was saved without its bundle. Ask the person to install `hvd-diagram.zip` (see its README) and stop.

## Invocation

```
/hvd-diagram [figma|drawio|both] [light|dark|both] <source>
```

- Format defaults to `both`. Theme defaults to `both`.
- `<source>` is a document path plus the section or figure (for example `govern.md "Validated architecture"`), or pasted text, or a brief in the format below.

Examples:

```
/hvd-diagram both docs/vault-agent.md "Figure 1"
/hvd-diagram drawio light
  figure: Figure 2, Nomad workloads read secrets from Vault
  doc: docs/nomad-vault.md, section "Workload identity", steps 1-6
```

### Brief

Most of this comes from the document. Ask the person only for what the document does not settle, in one message, and only if a wrong guess would change the figure's meaning.

| Field | Needed | Example |
|---|---|---|
| `doc` | Yes, or a pasted section | `docs/govern.md`, section "Validated architecture" |
| `figure` | Yes | `Figure 1: Reference architecture for agent-authored changes` |
| `steps` | If the section has a numbered list | `1-8` (each step gets a badge) |
| `columns` | Optional | `Review | VCS | HCP Terraform | Cloud accounts` |
| `products` | Optional | `HCP Terraform, Vault, GitHub, AWS` (drives icons) |
| `boundaries` | Optional | `agent execution boundary; agent divider: sandbox below, promotion above` |
| `out` | Optional | Defaults to a `diagrams/` folder next to the document |
| `stem` | Optional | Defaults to `hvd-<product>-<pattern>-<figure-slug>` |

## Workflow

1. **Parse the request.** Format, theme, source. Defaults: both formats, both themes.
2. **Read the source.** Find the numbered list the figure illustrates. Every step becomes a badge on the element it describes. Note the document's exact names for components.
3. **Read `reference/style.md`, `reference/spec.md`, and the closest example** in `examples/`.
4. **Draft an inventory** before any coordinates: a table of element, spec type, icon, caption (1 to 3 words), column, badge; then the connectors as `from -> to : verb (solid|dotted)`. Check it against the content rules. If a step cannot be drawn without inventing a component, ask.
5. **Lay out the spec.** Write `<out>/<stem>.yaml`. Start from the grid in `spec.md`. Compute connector endpoints from the anchor table so arrows land on tile edges. Set `from`/`to` on every connector that touches an element. Order: headers, containers and zones, connectors, then tiles and boxes on top.
6. **Build.**
   ```shell
   python3 <skill>/scripts/hvd_diagram.py build <out>/<stem>.yaml --format <fmt> --theme <theme> --out <out> --png
   ```
   Fix every `spec error`, `figma:` and `drawio:` line. Fix every `layout:` warning; the bar is zero.
7. **Look at the PNG.** Open the light preview (and the dark one) and run the self-review checklist at the end of `style.md`. Typical fixes: uneven spacing between columns, a label sitting on a line, a bus that crosses another connector, too much empty space (reduce `height`). Rebuild after each change. Two or three rounds is normal.
8. **Deliver.** Give the paths of the `.svg` and `.drawio` files, the PNG previews, and the spec. State the badge-to-step mapping in one line, and anything you had to decide that the document did not settle. Add the import steps from `reference/import.md` for the formats produced.

If the person later edits the figure in Figma or draw.io, that file becomes the source of truth. Do not regenerate over it from the spec without asking.

## Setup

- Python 3.9+ with PyYAML (`pip install pyyaml`). Specs can also be JSON, which needs nothing extra.
- PNG previews need Node and Playwright with Chromium (`npm i -g playwright && npx playwright install chromium`). Without them the build still writes SVG and draw.io; say that the previews were skipped and that the layout was checked only by the lint.
- Fonts: the text metrics for Inter and JetBrains Mono are bundled, so the builder does not need the fonts installed. The previews look right only if Inter and JetBrains Mono are installed where Chromium runs.

## Limits

- The style has a zone only for HCP Terraform. Other HashiCorp products are monochrome tiles or container icons. Ask before inventing product-colored zones.
- Layout is by hand. There is no auto-layout; the lint and the preview are how you catch mistakes.
- draw.io has no medium font weight, so Inter Medium labels render as Regular there.
