# Figure spec reference

A figure is one YAML file. `hvd_diagram.py build` turns it into Figma SVG and draw.io files for light and dark. Coordinates are absolute pixels on the canvas, origin top-left. Coordinates are placed by hand: at this size a designed layout reads better than an automatic one, and the four examples in `examples/` show how.

```yaml
figure:
  stem: hvd-<product>-<pattern>-<figure-slug>   # file names; HVD convention
  title: "Figure 1: Reference architecture for ..."  # SVG <title>, draw.io page name
  alt: >-                                       # SVG <desc>: full alt text, written from the document
    One paragraph that walks the figure in reading order.
  width: 1600
  height: 920

elements:          # drawn in this order; later elements sit on top
  - header: {x: 40, w: 200, label: Review}
  - tile: {name: reviewer, cx: 140, y: 420, icon: users, caption: Reviewer, badge: 5}
  - conn: {name: approve, pts: [[164, 444], [361, 444]], label: approve, dotted: true, from: reviewer, to: dev-branch}
```

Each element is a one-key mapping. `name` values must be unique within a figure. They become the Figma layer names (`tile-reviewer`) and the draw.io cell ids, so use the document's term in kebab case.

## Elements

### header
`{x, w, label, y: 36}`. Column header: rule from `x` to `x + w` at `y`, label left-aligned 22 px below. Column header labels may be longer than three words when they name a product ("HCP Terraform or Terraform Enterprise").

### tile
`{name, cx, y, icon, caption, badge, stacked, size: 48}`.

- `cx` is the horizontal centre, `y` the top edge.
- `caption` is a string or a list of lines (two lines at most). The first line's centre is at `y + size + 16`; each further line adds 19.
- `badge` puts a numbered badge on the tile's top-right corner.
- `stacked: true` draws two offset copies behind the tile for parallel instances. The badge moves 10 px up and right.

Anchor points for connectors (48 px tile):

| Point | Coordinates |
|---|---|
| Left edge, middle | `(cx - 24, y + 24)` |
| Right edge, middle | `(cx + 24, y + 24)` |
| Top edge, centre | `(cx, y)` |
| Bottom of the caption (connector arriving from below) | `(cx, y + 48 + 16 + 19 * (lines - 1) + 14)` |

### container
`{name, x, y, w, h, icon, label}`. Grey outline with a 34 px icon tile overlapping the top-left corner (at `x - 10, y - 10`) and the label on the top border at `x + 40`. Use it for the Git provider, a command, a folder, a Kubernetes or Vault cluster. Put it before its contents in the list.

### zone
`{name, x, y, w, h, label, dashed: false}`. Lavender HCP Terraform zone with the purple Terraform tile on the corner and a purple label at `(x + 36, y + 20)`. Only for HCP Terraform or Terraform Enterprise. Put it before its contents.

### box
`{name, x, y, w, h, label, fill: purple, mono: false}`. Solid box with a centred white label (string or list of lines). Workspace: `w: 210, h: 56` with two lines ("Production", "workspace"). `fill: black` for a terminal outcome. `mono: true` for an identifier.

### cells
`{name, x, y, w, h, labels, horizontal: false}`. Pipeline of cells. `w` and `h` are for one cell. Stacked (default): total height `h * len(labels)`. Horizontal: total width `w * len(labels)`. Stacked run pipeline: `w: 170, h: 58`. Horizontal: `w: 72, h: 56`.

### conn
`{name, pts, label, at, label_anchor: start, label_dx: 8, label_dy: 0, dotted: false, start: true, arrow: true, mono: false, from, to}`.

- `pts`: two or more points. Keep segments horizontal or vertical. The arrowhead tip is the last point, so end exactly on the target's edge.
- `label`: a short verb or identifier. `at` is the anchor: with `label_anchor: middle` the label is centred on `at`; with `start` (default) it starts `label_dx` px right of `at`. Without `at`, the label is centred 14 px above the first segment.
  - Horizontal connector: put the label above the line, `at: [midpoint_x, line_y - 14]`, `label_anchor: middle`.
  - Vertical connector: put it to the right, `at: [line_x, midpoint_y]`, default anchor, `label_dx: 8` to `16`.
- `dotted: true` for human or asynchronous steps (approve, merge, confirm, write).
- `start: false` drops the open circle (use it on branches of a bus). `arrow: false` drops the head (use it for segments that feed a bus).
- `from` / `to`: the `name` of the element the connector starts or ends on. They do not change the SVG. In draw.io they attach the edge to that element at the same point, so the edge follows when someone moves the element. Set them whenever an endpoint touches a tile, box, cells or container. Leave them off for bus junctions.
- Draw connectors before the tiles they touch, so the tile covers the line end.

### badge
`{x, y, k}`. A free-standing numbered badge centred on `(x, y)`. Use it on a connector (the step is the transfer itself) or on the corner of a box or pipeline. For a tile, use the tile's `badge:` instead.

### boundary
`{name, x, y, w, h, label}`. Dashed grey rectangle with the label on the top border. Put it before its contents.

### divider
`{name, y, x1, x2, above, below}`. The agent boundary: dashed rule from `x1` to `x2` at `y`, `above` label 14 px above the right end, `below` 16 px below it. Typically `x1: 30, x2: 1570`.

### footer
`{x, w, label, y}`. Thin rule with a muted note under it, for the question a column answers.

### text
`{name, x, y, s, size: 14, weight: 400, color: text|muted|purple|#hex, anchor: start|middle|end, mono: false}`. Free text with its vertical centre at `y`. Use sparingly.

## Grid that works

These numbers come from the approved figures. Start from them and adjust.

| Item | Value |
|---|---|
| Canvas | 1600 wide, 30 to 40 px margins |
| Header rule | `y: 36`, label at 58 |
| First row of tiles | `y: 120` (top of tile) |
| Row pitch | 150 px (tile tops at 120, 270, 420) |
| Column pitch inside a container | 120 px between tile centres |
| Workspace box | 210 x 56, top at `tile_y - 4` so its middle lines up with the tile middle |
| Agent divider | 40 px below the lowest element of the upper band |
| Lower band | boundaries start 40 px below the divider |

## Commands

```shell
python3 scripts/hvd_diagram.py build fig.yaml --out out/ --png      # both formats, both themes, previews
python3 scripts/hvd_diagram.py build fig.yaml --format drawio --theme light
python3 scripts/hvd_diagram.py check fig.yaml                         # layout lint only
python3 scripts/hvd_diagram.py icons git                               # search icons
```

Exit codes: 0 ok, 1 format errors (Figma or draw.io safety), 2 spec error, 3 layout warnings with `--strict`.

## Layout warnings

| Warning | Usual fix |
|---|---|
| `text overlap` | Move one element, or shorten the caption to two lines. |
| `text on a shape` | A caption or label runs into a tile or box. Increase spacing. |
| `connector crosses text` | Reroute with an extra bend, or move the label (`at`). |
| `connector crosses a shape` | The path runs through a tile. Reroute around it. |
| `outside canvas` | Increase `height` or move the element in. |
| `long label` | Cut to three words. Move the explanation to the document. |
| `badge numbers are not continuous` | A step from the list is missing a badge. |
