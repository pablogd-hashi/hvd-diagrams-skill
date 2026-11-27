"""HVD diagram core: palette, font metrics, Flight icons, and the element builder.

The builder turns a figure spec (a list of HVD elements such as tiles, zones and connectors) into a
small backend-neutral scene. The scene has six primitive kinds:

    Group  named container, becomes an SVG <g id> and a draw.io group
    Rect   rectangle or ellipse, optionally with a centred label (workspace boxes, pipeline cells, badges)
    Text   live text, one or more lines, anchored start / middle / end at a vertical centre
    Line   polyline without arrowheads (column rules, the agent boundary divider)
    Icon   a Flight icon at a size and colour
    Edge   a connector: polyline, open start circle, arrowhead, optional label, optional terminals

All geometry lives here. svg.py and drawio.py only translate primitives, so the two outputs match.
"""
import json
import os
import re
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))

FONT = "Inter"
MONO = "JetBrains Mono"

# Palette of the approved v4 style. Light values follow published HVD figures; dark is derived.
PALETTE = {
    "light": dict(bg="#FFFFFF", text="#000000", muted="#656A76", rule="#000000", tile="#FFFFFF",
                  tilestroke="#C2C5CB", icon="#000000", line="#3B3D45", container="#C2C5CB",
                  lav="#F5EFFC", lavstroke="#9F70D8", purple="#7B42BC", purpletext="#7B42BC",
                  black="#000000", ontext="#FFFFFF", cell="#FFFFFF", cellstroke="#9F70D8", badge="#000000",
                  badgetext="#FFFFFF", boundary="#656A76"),
    "dark": dict(bg="#15181E", text="#EFEFF1", muted="#A3A7B0", rule="#EFEFF1", tile="#1B1F26",
                 tilestroke="#4C515C", icon="#EFEFF1", line="#C2C5CB", container="#4C515C",
                 lav="#211A2E", lavstroke="#8A5BC4", purple="#7B42BC", purpletext="#A067DA",
                 black="#000000", ontext="#FFFFFF", cell="#1B1F26", cellstroke="#8A5BC4", badge="#EFEFF1",
                 badgetext="#15181E", boundary="#A3A7B0"),
}

# ----------------------------------------------------------------------------- text metrics
_MET = json.load(open(os.path.join(HERE, "metrics.json"), encoding="utf-8"))
# (ascender + descender) / 2 / unitsPerEm: offset from a line's vertical centre to its baseline.
CENTRAL = {FONT: 0.36377, MONO: 0.36}


def font_key(family, weight):
    if family == MONO:
        return "Mono-700" if weight >= 600 else "Mono-500"
    return f"Inter-{min((400, 500, 600, 700), key=lambda w: abs(w - weight))}"


def text_width(s, family=FONT, weight=400, size=14):
    """Advance width in px from the bundled Inter / JetBrains Mono tables, kerning included."""
    m = _MET[font_key(family, weight)]
    adv, kern = m["adv"], m["kern"]
    w = sum(adv.get(c, adv["n"]) for c in s)
    w += sum(kern.get(s[i:i + 2], 0) for i in range(len(s) - 1))
    return w * size / 1000


# ----------------------------------------------------------------------------- icons
_ICONS = None


def icon_paths(name):
    """[(d, fill, evenodd, opacity)] for a Flight icon. Accepts 'vault', 'vault-24' or 'vault-color'."""
    global _ICONS
    if _ICONS is None:
        _ICONS = json.load(open(os.path.join(HERE, "icons.json")))
    key = name[:-3] if name.endswith("-24") else name
    if key not in _ICONS:
        close = [k for k in _ICONS if key.split("-")[0] in k][:12]
        raise KeyError(f"unknown Flight icon '{name}'. Similar: {', '.join(close) or 'none'}. "
                       f"Run: hvd_diagram.py icons <word>")
    out = []
    for p in _ICONS[key]:
        d, fill = p[0], p[1]
        even = len(p) > 2 and p[2] == 1
        op = p[3] if len(p) > 3 else None
        out.append((d, fill, even, op))
    return out


def icon_names():
    icon_paths("robot")
    return sorted(_ICONS)


# ----------------------------------------------------------------------------- scene primitives
@dataclass
class Text:
    id: str
    x: float               # anchor x
    y: float               # vertical centre of the first line
    lines: List[str]
    size: float
    weight: int
    color: str
    anchor: str = "start"  # start | middle | end
    family: str = FONT
    lh: float = 19         # line height for multi-line labels
    bg: Optional[str] = None  # draw.io only: label background (boundary labels sit on the dashed line)

    def width(self):
        return max(text_width(s, self.family, self.weight, self.size) for s in self.lines)

    def left(self, s=None):
        w = text_width(s, self.family, self.weight, self.size) if s is not None else self.width()
        return self.x - (w / 2 if self.anchor == "middle" else w if self.anchor == "end" else 0)

    def bbox(self):
        w = self.width()
        top = self.y - self.size * 0.6
        return (self.left(), top, w, (len(self.lines) - 1) * self.lh + self.size * 1.2)


@dataclass
class Rect:
    id: str
    x: float
    y: float
    w: float
    h: float
    fill: str
    stroke: str
    sw: float = 1.2
    rx: float = 2
    dash: Optional[str] = None
    shape: str = "rect"          # rect | ellipse
    label: Optional[Text] = None  # centred label (workspace box, pipeline cell, badge number)
    solid: bool = False          # lint: text from other elements must not sit on it

    def bbox(self):
        return (self.x, self.y, self.w, self.h)


@dataclass
class Line:
    id: str
    pts: List[Tuple[float, float]]
    stroke: str
    sw: float = 1.4
    dash: Optional[str] = None


@dataclass
class Icon:
    id: str
    name: str
    x: float
    y: float
    size: float
    color: str              # replaces currentColor; brand fills (the -color icons) are kept

    def bbox(self):
        return (self.x, self.y, self.size, self.size)


@dataclass
class Edge:
    id: str
    pts: List[Tuple[float, float]]
    color: str
    bg: str
    width: float = 1.5
    dotted: bool = False
    start: bool = True
    arrow: bool = True
    label: Optional[Text] = None
    source: Optional[str] = None   # group id of the element the edge starts on (draw.io terminal)
    target: Optional[str] = None


@dataclass
class Group:
    id: str
    kind: str
    children: list = field(default_factory=list)

    def walk(self):
        for c in self.children:
            yield c
            if isinstance(c, Group):
                yield from c.walk()

    def bbox(self):
        boxes = []
        for c in self.walk():
            if isinstance(c, (Rect, Icon, Text)):
                boxes.append(c.bbox())
            elif isinstance(c, Line):
                xs, ys = [p[0] for p in c.pts], [p[1] for p in c.pts]
                boxes.append((min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)))
        x0 = min(b[0] for b in boxes)
        y0 = min(b[1] for b in boxes)
        x1 = max(b[0] + b[2] for b in boxes)
        y1 = max(b[1] + b[3] for b in boxes)
        return (x0, y0, x1 - x0, y1 - y0)


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-") or "node"


# ----------------------------------------------------------------------------- element builder
class Diagram:
    """Builds the scene for one figure in one theme. Every public method is one spec element type."""

    ELEMENTS = ("header", "footer", "tile", "zone", "container", "boundary", "box", "cells", "conn", "badge",
                "divider", "text")

    def __init__(self, width, height, theme="light", title="", alt="", stem="figure"):
        self.w, self.h, self.theme = width, height, theme
        self.title, self.alt, self.stem = title, alt, stem
        self.v = PALETTE[theme]
        self.root: List = []
        self.ids = set()
        self.names = {}          # element name -> group id, for connector terminals

    # -------------------------------------------------------------- helpers
    def uid(self, base):
        base = slug(base)
        k, i = base, 2
        while k in self.ids:
            k, i = f"{base}-{i}", i + 1
        self.ids.add(k)
        return k

    def group(self, kind, name):
        g = Group(self.uid(f"{kind}-{name}"), kind)
        self.root.append(g)
        self.names.setdefault(slug(name), g.id)
        return g

    def color(self, c, default):
        """Spec colours are palette tokens (text, muted, purple) or hex values."""
        if c is None:
            return self.v[default]
        if c == "purple":
            return self.v["purpletext"]
        return self.v.get(c, c)

    def _text(self, name, x, y, lines, size=14.5, weight=400, color=None, anchor="middle", family=FONT,
              lh=19, bg=None):
        lines = [lines] if isinstance(lines, str) else list(lines)
        return Text(self.uid(name), x, y, lines, size, weight, color or self.v["text"], anchor, family, lh, bg)

    def _badge(self, name, x, y, k):
        lab = self._text(f"{name}-number", x, y + 0.5, str(k), 12, 700, self.v["badgetext"])
        return Rect(self.uid(f"badge-{name}"), x - 10, y - 10, 20, 20, self.v["badge"], "none", 0, 10,
                    shape="ellipse", label=lab, solid=True)

    def _icon(self, name, icon, x, y, size, color):
        icon_paths(icon)  # fail early on an unknown icon
        return Icon(self.uid(f"icon-{name}"), icon, x, y, size, color)

    # -------------------------------------------------------------- elements
    def header(self, x, w, label, y=36):
        """Column header: a 2 px rule with the label under it, left-aligned."""
        g = self.group("column", label)
        g.children += [Line(self.uid(f"{label}-rule"), [(x, y), (x + w, y)], self.v["rule"], 2),
                       self._text(f"{label}-label", x, y + 22, label, 17, 500, anchor="start")]

    def footer(self, x, w, label, y):
        """Thin rule with a muted note under it: the question a column answers."""
        g = self.group("note", label)
        g.children += [Line(self.uid(f"{label}-rule"), [(x, y), (x + w, y)], self.v["tilestroke"], 1),
                       self._text(f"{label}-text", x, y + 20, label, 14.5, 400, self.v["muted"], "start")]

    def tile(self, name, cx, y, icon, caption=(), size=48, badge=None, stacked=False, caption_color=None):
        """Icon tile centred on cx with its top at y. Caption lines (1 to 3 words each) sit under it.
        stacked: two offset tiles behind it, for parallel instances such as subagents."""
        v = self.v
        g = self.group("tile", name)
        if stacked:
            for k in (2, 1):
                g.children.append(Rect(self.uid(f"{name}-stack-{k}"), cx - size / 2 + 5 * k, y - 5 * k, size, size,
                                       v["tile"], v["tilestroke"], 1.2, 3, solid=True))
        g.children.append(Rect(self.uid(f"{name}-tile"), cx - size / 2, y, size, size, v["tile"],
                               v["tilestroke"], 1.2, 3, solid=True))
        isz = 24 if size >= 44 else 20
        g.children.append(self._icon(name, icon, cx - isz / 2, y + (size - isz) / 2, isz, v["icon"]))
        caption = [caption] if isinstance(caption, str) else list(caption)
        if caption:
            g.children.append(self._text(f"{name}-caption", cx, y + size + 16, caption, 14.5, 400,
                                         self.color(caption_color, "text")))
        if badge is not None:
            off = 10 if stacked else 0
            g.children.append(self._badge(name, cx + size / 2 + off, y - off, badge))

    def zone(self, name, x, y, w, h, label=None, dashed=False):
        """Lavender HCP Terraform zone with the purple Terraform tile on its top-left corner."""
        v = self.v
        g = self.group("zone", name)
        g.children.append(Rect(self.uid(f"{name}-area"), x, y, w, h, v["lav"], v["lavstroke"], 1.4, 2,
                               dash="7 5" if dashed else None))
        g.children.append(Rect(self.uid(f"{name}-logo-tile"), x - 10, y - 10, 34, 34, v["purple"], "none", 0, 3))
        g.children.append(self._icon(name, "terraform", x - 3, y - 3, 20, "#FFFFFF"))
        if label:
            g.children.append(self._text(f"{name}-label", x + 36, y + 20, label, 14, 500, v["purpletext"],
                                         "start"))

    def container(self, name, x, y, w, h, icon, label=None):
        """Grey container (Git provider, a command, a cluster) with an icon tile on its corner and the
        label on its top border."""
        v = self.v
        g = self.group("container", name)
        g.children.append(Rect(self.uid(f"{name}-outline"), x, y, w, h, "none", v["container"], 1.2, 2))
        g.children.append(Rect(self.uid(f"{name}-icon-tile"), x - 10, y - 10, 34, 34, v["tile"],
                               v["tilestroke"], 1.2, 3))
        g.children.append(self._icon(name, icon, x - 3, y - 3, 20, v["icon"]))
        if label:
            lw = text_width(label, FONT, 500, 14)
            g.children.append(Rect(self.uid(f"{name}-label-bg"), x + 34, y - 9, lw + 12, 18, v["bg"], "none", 0, 0))
            g.children.append(self._text(f"{name}-label", x + 40, y, label, 14, 500, v["muted"], "start"))

    def boundary(self, name, x, y, w, h, label):
        """Dashed boundary (agent execution, sandbox, network) with its label on the top edge."""
        v = self.v
        g = self.group("boundary", name)
        g.children.append(Rect(self.uid(f"{name}-outline"), x, y, w, h, "none", v["boundary"], 1.2, 2,
                               dash="7 5"))
        lw = text_width(label, FONT, 500, 13.5)
        g.children.append(Rect(self.uid(f"{name}-label-bg"), x + 10, y - 9, lw + 12, 18, v["bg"], "none", 0, 0))
        g.children.append(self._text(f"{name}-label", x + 16, y, label, 13.5, 500, v["muted"], "start"))

    def box(self, name, x, y, w, h, label, fill="purple", mono=False):
        """Solid box with white text. fill: purple for an HCP Terraform workspace, black for a terminal
        outcome such as a pull request. mono: JetBrains Mono, for identifiers."""
        v = self.v
        g = self.group("box", name)
        lines = [label] if isinstance(label, str) else list(label)
        lab = self._text(f"{name}-label", x + w / 2, y + h / 2 - (len(lines) - 1) * 9.5, lines, 15, 500,
                         v["ontext"], family=MONO if mono else FONT)
        g.children.append(Rect(self.uid(f"{name}-fill"), x, y, w, h, v.get(fill, fill), "none", 0, 2,
                               label=lab, solid=True))

    def cells(self, name, x, y, w, h, labels, horizontal=False):
        """Run pipeline: Plan / Policy / Apply cells, stacked (default) or side by side. w, h are per cell."""
        v = self.v
        g = self.group("pipeline", name)
        for i, lab in enumerate(labels):
            cx, cy = (x + i * w, y) if horizontal else (x, y + i * h)
            t = self._text(f"{name}-{lab}-label", cx + w / 2, cy + h / 2, lab, 15, 400)
            g.children.append(Rect(self.uid(f"{name}-{lab}"), cx, cy, w, h, v["cell"], v["cellstroke"], 1.4, 0,
                                   label=t, solid=True))

    def conn(self, name, pts, label=None, at=None, dotted=False, start=True, arrow=True, label_anchor="start",
             label_dx=8, label_dy=0, mono=False, source=None, target=None):
        """Connector: open circle at the start, filled arrowhead at the end. Dotted for merges, reviews,
        approvals and other human or asynchronous steps. Verbs go on connectors, nouns on tiles."""
        v = self.v
        pts = [tuple(p) for p in pts]
        lab = None
        if label:
            if at is None:
                (x0, y0), (x1, y1) = pts[0], pts[1]
                at = ((x0 + x1) / 2, (y0 + y1) / 2 - 14)
                label_anchor = "middle"
            lx, ly = at
            lab = self._text(f"{name}-label", lx + (label_dx if label_anchor == "start" else 0), ly + label_dy,
                             label, 13.5, 500 if mono else 400, v["text"], label_anchor, MONO if mono else FONT)
        e = Edge(self.uid(f"connector-{name}"), pts, v["line"], v["bg"], 1.8 if dotted else 1.5, dotted, start,
                 arrow, lab, source, target)
        self.root.append(e)

    def badge(self, x, y, k, name=None):
        """Black numbered badge centred on (x, y). The number matches the numbered list in the document."""
        g = self.group("badge", name or f"step-{k}")
        g.children.append(self._badge(name or f"step-{k}", x, y, k))

    def divider(self, name, y, x1, x2, above, below):
        """The agent boundary: a dashed horizontal rule with the workflow names above and below it."""
        v = self.v
        g = self.group("boundary", name)
        g.children += [Line(self.uid(f"{name}-line"), [(x1, y), (x2, y)], v["boundary"], 1.4, "8 6"),
                       self._text(f"{name}-above", x2, y - 14, above, 13.5, 600, v["muted"], "end"),
                       self._text(f"{name}-below", x2, y + 16, below, 13.5, 600, v["muted"], "end")]

    def text(self, name, x, y, s, size=14, weight=400, color=None, anchor="start", mono=False):
        """Free text, for a note under a figure. Use sparingly: explanations belong in the document."""
        g = self.group("note", name)
        g.children.append(self._text(f"{name}-text", x, y, s, size, weight, self.color(color, "text"), anchor,
                                     MONO if mono else FONT))

    # -------------------------------------------------------------- spec
    def resolve_terminals(self):
        for e in self.root:
            if isinstance(e, Edge):
                for attr in ("source", "target"):
                    ref = getattr(e, attr)
                    if ref is not None:
                        if slug(ref) not in self.names:
                            raise KeyError(f"{e.id}: {attr} '{ref}' does not name an element")
                        setattr(e, attr, self.names[slug(ref)])


def build(spec, theme):
    """Spec dict -> Diagram scene for one theme."""
    fig = spec["figure"]
    d = Diagram(fig["width"], fig["height"], theme, fig.get("title", ""), fig.get("alt", ""), fig["stem"])
    for i, el in enumerate(spec["elements"]):
        if not isinstance(el, dict) or len(el) != 1:
            raise ValueError(f"element {i}: expected one key such as 'tile:', got {el!r}")
        kind, args = next(iter(el.items()))
        if kind not in Diagram.ELEMENTS:
            raise ValueError(f"element {i}: unknown type '{kind}'. Types: {', '.join(Diagram.ELEMENTS)}")
        if kind == "conn":
            args = dict(args)
            args["source"] = args.pop("from", args.get("source"))
            args["target"] = args.pop("to", args.get("target"))
        try:
            getattr(d, kind)(**args)
        except TypeError as exc:
            raise ValueError(f"element {i} ({kind}): {exc}") from None
    d.resolve_terminals()
    return d
