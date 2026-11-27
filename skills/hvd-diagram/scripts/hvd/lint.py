"""Checks run on every build.

layout(d)      geometry problems in the scene: text that collides with other text, sits on a tile or
               box it does not belong to, or is crossed by a connector; connectors that run through a
               tile; anything outside the canvas; labels longer than the style allows.
figma(svg)     the SVG contains only what Figma imports as editable layers.
drawio(xml, svg_labels)  the .drawio file parses, ids are unique, terminals exist, and it carries
               exactly the same labels as the SVG.
"""
import collections
import re
import xml.etree.ElementTree as ET

from .core import Edge, Group, Icon, Line, Rect, Text


def _flatten(d):
    """(owner index, primitive) pairs. Rect labels and edge labels belong to their shape's owner."""
    out = []
    for i, c in enumerate(d.root):
        items = list(c.walk()) if isinstance(c, Group) else [c]
        for p in items:
            out.append((i, p))
            if isinstance(p, Rect) and p.label:
                out.append((i, p.label))
            if isinstance(p, Edge) and p.label:
                out.append((i, p.label))
    return out


def _hit(a, b, pad=0.0):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return ax + pad < bx + bw and bx + pad < ax + aw and ay + pad < by + bh and by + pad < ay + ah


def _seg_hits_box(p, q, box, shrink=1.0):
    """Liang-Barsky clip of segment p-q against box shrunk by `shrink` px."""
    x, y, w, h = box[0] + shrink, box[1] + shrink, box[2] - 2 * shrink, box[3] - 2 * shrink
    if w <= 0 or h <= 0:
        return False
    (x0, y0), (x1, y1) = p, q
    dx, dy = x1 - x0, y1 - y0
    t0, t1 = 0.0, 1.0
    for pp, qq in ((-dx, x0 - x), (dx, x + w - x0), (-dy, y0 - y), (dy, y + h - y0)):
        if pp == 0:
            if qq < 0:
                return False
        else:
            t = qq / pp
            if pp < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
            if t0 > t1:
                return False
    return True


def _name(p):
    return p.id


def layout(d):
    warns = []
    flat = _flatten(d)
    badge_text = {id(p.label) for _, p in flat if isinstance(p, Rect) and p.shape == "ellipse" and p.label}
    # Badges sit on shape corners and on connectors by design, so their numbers are not checked.
    texts = [(o, p) for o, p in flat if isinstance(p, Text) and id(p) not in badge_text]
    solids = [(o, p) for o, p in flat if isinstance(p, Rect) and p.solid]
    # Stacked-tile offsets sit behind the main tile; a connector leaving the main tile may cross them.
    tiles = [(o, p) for o, p in solids if p.shape != "ellipse" and "-stack-" not in p.id]
    edges = [(o, p) for o, p in flat if isinstance(p, Edge)]

    for o, p in flat:
        if isinstance(p, (Text, Rect, Icon)):
            x, y, w, h = p.bbox()
            if x < 0 or y < 0 or x + w > d.w or y + h > d.h:
                warns.append(f"outside canvas: {_name(p)} at ({x:.0f},{y:.0f},{w:.0f}x{h:.0f}), "
                             f"canvas {d.w}x{d.h}")

    for i, (o1, t1) in enumerate(texts):
        for o2, t2 in texts[i + 1:]:
            if o1 != o2 and _hit(t1.bbox(), t2.bbox(), 1):
                warns.append(f"text overlap: '{' '.join(t1.lines)}' and '{' '.join(t2.lines)}'")
        for o2, r in solids:
            if o1 != o2 and _hit(t1.bbox(), r.bbox(), 1):
                warns.append(f"text on a shape: '{' '.join(t1.lines)}' overlaps {_name(r)}")

    # Outlines (containers, zones, boundaries): a label from another element must not straddle the border.
    # Connector labels may cross a border; the approved figures do that where a flow enters a container.
    edge_labels = {id(p.label) for _, p in flat if isinstance(p, Edge) and p.label}
    outlines = [(o, p) for o, p in flat if isinstance(p, Rect) and not p.solid and p.sw and p.w > 60 and p.h > 60]
    for o1, t in texts:
        if id(t) in edge_labels:
            continue
        tb = t.bbox()
        for o2, r in outlines:
            if o1 == o2 or not _hit(tb, r.bbox(), 1):
                continue
            x, y, w, h = r.bbox()
            inside = tb[0] >= x and tb[1] >= y and tb[0] + tb[2] <= x + w and tb[1] + tb[3] <= y + h
            if not inside:
                warns.append(f"text on a border: '{' '.join(t.lines)}' crosses the outline of {_name(r)}")

    for o, e in edges:
        for a, b in zip(e.pts, e.pts[1:]):
            for o2, t in texts:
                if t is e.label:
                    continue
                if _seg_hits_box(a, b, t.bbox(), 2):
                    warns.append(f"connector crosses text: {e.id} through '{' '.join(t.lines)}'")
            for o2, r in tiles:
                if _seg_hits_box(a, b, r.bbox(), 4):
                    warns.append(f"connector crosses a shape: {e.id} through {_name(r)}")

    for o, t in texts:
        for s in t.lines:
            kind = getattr(d.root[o], "kind", "")
            if len(s.split()) > 3 and kind not in ("note", "column", "boundary"):
                warns.append(f"long label ({len(s.split())} words): '{s}'. The style uses 1 to 3 words.")

    nums = sorted({int(p.label.lines[0]) for _, p in flat
                   if isinstance(p, Rect) and p.shape == "ellipse" and p.label and p.label.lines[0].isdigit()})
    if nums and nums != list(range(1, nums[-1] + 1)):
        warns.append(f"badge numbers are not continuous: {nums}")
    return sorted(set(warns), key=warns.index)


# ----------------------------------------------------------------------------- Figma safety
NS = "{http://www.w3.org/2000/svg}"
BANNED_TAGS = {"filter", "mask", "clipPath", "marker", "style", "use", "image", "foreignObject",
               "linearGradient", "radialGradient", "pattern", "symbol", "tspan"}
BANNED_ATTRS = {"filter", "mask", "clip-path", "class", "style", "text-anchor", "dominant-baseline",
                "marker-start", "marker-end", "marker-mid", "letter-spacing"}
DRAWABLE = {"rect", "path", "circle", "line", "text", "polygon", "polyline", "ellipse"}


def svg_labels(svg_text):
    root = ET.fromstring(svg_text)
    return collections.Counter(t.text for t in root.iter(NS + "text"))


def figma(svg_text):
    errs = []
    root = ET.fromstring(svg_text)
    ids = collections.Counter(e.get("id") for e in root.iter() if e.get("id"))
    errs += [f"duplicate id {i}" for i, c in ids.items() if c > 1]
    parent = {c: p for p in root.iter() for c in p}
    for e in root.iter():
        tag = e.tag.replace(NS, "")
        if tag in BANNED_TAGS:
            errs.append(f"banned element <{tag}>")
        for a, v in e.attrib.items():
            if a in BANNED_ATTRS:
                errs.append(f"banned attribute {a} on <{tag}>")
            if "currentColor" in v or ("%" in v and a in ("width", "height")):
                errs.append(f"unresolved value {a}={v} on <{tag}>")
        if tag == "text":
            for a in ("font-family", "font-size", "font-weight", "fill", "x", "y"):
                if not e.get(a):
                    errs.append(f"text '{e.text}' missing {a}")
        if tag in DRAWABLE and e.get("id") != "background":
            p = parent.get(e)
            while p is not None and not (p.tag == NS + "g" and p.get("id")):
                p = parent.get(p)
            if p is None:
                errs.append(f"<{tag}> {e.get('id') or e.text or ''} is outside a named group")
    return errs


# ----------------------------------------------------------------------------- draw.io sanity
def drawio(xml_text, labels):
    errs = []
    root = ET.fromstring(xml_text)
    cells = list(root.iter("mxCell"))
    ids = collections.Counter(c.get("id") for c in cells)
    errs += [f"duplicate cell id {i}" for i, k in ids.items() if k > 1]
    for c in cells:
        for a in ("parent", "source", "target"):
            if c.get(a) and c.get(a) not in ids:
                errs.append(f"cell {c.get('id')}: {a} '{c.get(a)}' does not exist")
    got = collections.Counter()
    for c in cells:
        v = c.get("value")
        if v:
            for s in v.split("\n"):
                got[s] += 1
    if got != labels:
        errs.append(f"labels differ from the SVG: missing {dict(labels - got)}, extra {dict(got - labels)}")
    for c in cells:
        st = c.get("style") or ""
        m = re.search(r"image=data:image/svg\+xml,([A-Za-z0-9+/=]+)", st)
        if "shape=image" in st and not m:
            errs.append(f"cell {c.get('id')}: image style without an inline SVG")
    return errs
