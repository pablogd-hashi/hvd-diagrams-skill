"""draw.io (.drawio) writer.

Maps the scene onto native draw.io cells so the file edits like a hand-made diagram:
- each HVD element is a draw.io group (select it to move tile, icon, caption and badge together);
- workspace boxes, pipeline cells and badges are shapes with their text as the shape's own label;
- connectors are real edges with an open-circle start and a block arrowhead. When the spec names
  `from:` / `to:`, the edge is attached to those elements at the same points, so it follows them;
- icons are embedded SVG images (data URIs), recoloured per theme.

Light and dark are separate files, matching the SVG output names.
"""
import base64
from xml.sax.saxutils import escape, quoteattr

from .core import FONT, MONO, Edge, Group, Icon, Line, Rect, Text, icon_paths

FONT_SOURCE = {
    FONT: "https%3A%2F%2Ffonts.googleapis.com%2Fcss%3Ffamily%3DInter",
    MONO: "https%3A%2F%2Ffonts.googleapis.com%2Fcss%3Ffamily%3DJetBrains%2BMono",
}


def n(v):
    return f"{v:.2f}".rstrip("0").rstrip(".")


def style(**kv):
    parts = []
    for k, v in kv.items():
        if v is None:
            continue
        parts.append(k if v is True else f"{k}={v}")
    return ";".join(parts) + ";"


def font(t: Text):
    return dict(fontFamily=t.family, fontSource=FONT_SOURCE[t.family], fontSize=n(t.size), fontColor=t.color,
                fontStyle=1 if t.weight >= 600 else 0)


def value(t: Text):
    # Newlines must be character references inside an XML attribute.
    return escape("\n".join(t.lines)).replace("\n", "&#xa;")


class Writer:
    def __init__(self, d):
        self.d = d
        self.cells = []
        self.bbox = {}  # group id -> absolute bbox, for edge terminals

    def vertex(self, cid, val, st, x, y, w, h, parent, origin):
        ox, oy = origin
        self.cells.append(f'<mxCell id={quoteattr(cid)} value="{val}" style={quoteattr(st)} vertex="1" '
                          f'parent="{parent}"><mxGeometry x="{n(x - ox)}" y="{n(y - oy)}" width="{n(w)}" '
                          f'height="{n(h)}" as="geometry"/></mxCell>')

    # ------------------------------------------------------------ primitives
    def text(self, t: Text, parent, origin):
        w = t.width() + 6
        h = (len(t.lines) - 1) * t.lh + t.size * 1.4
        align = {"start": "left", "middle": "center", "end": "right"}[t.anchor]
        x = t.x - 3 if t.anchor == "start" else t.x - w / 2 if t.anchor == "middle" else t.x - w + 3
        st = style(text=True, html=0, shape="text", align=align, verticalAlign="top" if len(t.lines) > 1 else "middle",
                   whiteSpace="nowrap", spacing=0, spacingLeft=3 if t.anchor == "start" else None,
                   strokeColor="none", fillColor=t.bg or "none", **font(t))
        top = t.y - t.size * 0.7
        self.vertex(t.id, value(t), st, x, top, w, h, parent, origin)

    def rect(self, r: Rect, parent, origin):
        common = dict(html=0, whiteSpace="wrap", fillColor=r.fill,
                      strokeColor=r.stroke if r.sw else "none", strokeWidth=n(r.sw) if r.sw else None)
        if r.dash:
            common.update(dashed=1, fixDash=1, dashPattern=r.dash)
        if r.shape == "ellipse":
            st = style(ellipse=True, shape="ellipse", perimeter="ellipsePerimeter", aspect="fixed", **common, **(font(r.label) if r.label else {}))
        else:
            st = style(rounded=1 if r.rx else 0, absoluteArcSize=1 if r.rx else None,
                       arcSize=n(2 * r.rx) if r.rx else None, **common,
                       verticalAlign="middle", **(font(r.label) if r.label else {}))
        self.vertex(r.id, value(r.label) if r.label else "", st, r.x, r.y, r.w, r.h, parent, origin)

    def icon(self, i: Icon, parent, origin):
        paths = []
        for d, fill, even, op in icon_paths(i.name):
            f = i.color if fill == "currentColor" else fill
            extra = (' fill-rule="evenodd" clip-rule="evenodd"' if even else "") + (f' opacity="{op}"' if op else "")
            paths.append(f'<path d="{d}" fill="{f}"{extra}/>')
        svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none">'
               + "".join(paths) + "</svg>")
        b64 = base64.b64encode(svg.encode()).decode()
        st = style(shape="image", aspect="fixed", imageAspect=0, verticalLabelPosition="bottom",
                   verticalAlign="top", editableCssRules=None, image=f"data:image/svg+xml,{b64}")
        self.vertex(i.id, "", st, i.x, i.y, i.size, i.size, parent, origin)

    def points_xml(self, pts, origin, offset=None, terminals=(None, None)):
        ox, oy = origin
        src, dst = pts[0], pts[-1]
        mids = "".join(f'<mxPoint x="{n(x - ox)}" y="{n(y - oy)}"/>' for x, y in pts[1:-1])
        arr = f'<Array as="points">{mids}</Array>' if mids else ""
        off = f'<mxPoint x="{n(offset[0])}" y="{n(offset[1])}" as="offset"/>' if offset else ""
        return (f'<mxGeometry relative="1" as="geometry">'
                f'<mxPoint x="{n(src[0] - ox)}" y="{n(src[1] - oy)}" as="sourcePoint"/>'
                f'<mxPoint x="{n(dst[0] - ox)}" y="{n(dst[1] - oy)}" as="targetPoint"/>{arr}{off}</mxGeometry>')

    def line(self, l: Line, parent, origin):
        st = style(endArrow="none", startArrow="none", html=0, rounded=0, edgeStyle="none",
                   strokeColor=l.stroke, strokeWidth=n(l.sw),
                   **(dict(dashed=1, fixDash=1, dashPattern=l.dash) if l.dash else {}))
        self.cells.append(f'<mxCell id={quoteattr(l.id)} style={quoteattr(st)} edge="1" parent="{parent}">'
                          f'{self.points_xml(l.pts, origin)}</mxCell>')

    def edge(self, e: Edge):
        kv = dict(edgeStyle="none", rounded=0, html=0, strokeColor=e.color, strokeWidth=n(e.width),
                  endArrow="block" if e.arrow else "none", endFill=1, endSize=7,
                  startArrow="oval" if e.start else "none", startFill=0, startSize=7,
                  labelBackgroundColor="none")
        if e.dotted:
            kv.update(dashed=1, fixDash=1, dashPattern="2 4")
        attrs = ""
        for attr, pt, pre in ((e.source, e.pts[0], "exit"), (e.target, e.pts[-1], "entry")):
            if attr:
                bx, by, bw, bh = self.bbox[attr]
                kv[f"{pre}X"] = n((pt[0] - bx) / bw if bw else 0.5)
                kv[f"{pre}Y"] = n((pt[1] - by) / bh if bh else 0.5)
                kv[f"{pre}Dx"], kv[f"{pre}Dy"], kv[f"{pre}Perimeter"] = 0, 0, 0
        if e.source:
            attrs += f' source="{e.source}"'
        if e.target:
            attrs += f' target="{e.target}"'
        offset, val = None, ""
        if e.label:
            t = e.label
            kv.update(font(t))
            w = t.width()
            cx = t.x + (w / 2 if t.anchor == "start" else -w / 2 if t.anchor == "end" else 0)
            mx, my = midpoint(e.pts)
            offset = (cx - mx, t.y - my)
            val = value(t)
        self.cells.append(f'<mxCell id={quoteattr(e.id)} value="{val}" style={quoteattr(style(**kv))} edge="1" '
                          f'parent="1"{attrs}>{self.points_xml(e.pts, (0, 0), offset)}</mxCell>')

    # ------------------------------------------------------------ tree
    def group(self, g: Group, parent, origin):
        x, y, w, h = g.bbox()
        self.bbox[g.id] = (x, y, w, h)
        # Explicit values: "group" alone relies on the draw.io stylesheet and renders filled elsewhere.
        self.vertex(g.id, "", "group;fillColor=none;strokeColor=none;pointerEvents=0;connectable=1;", x, y, w, h,
                    parent, origin)
        for c in g.children:
            self.node(c, g.id, (x, y))

    def node(self, c, parent, origin):
        if isinstance(c, Group):
            self.group(c, parent, origin)
        elif isinstance(c, Text):
            self.text(c, parent, origin)
        elif isinstance(c, Rect):
            self.rect(c, parent, origin)
        elif isinstance(c, Icon):
            self.icon(c, parent, origin)
        elif isinstance(c, Line):
            self.line(c, parent, origin)

    def render(self):
        d = self.d
        # Groups first in a dry pass so edges can reference any group's bbox, then emit in spec order.
        for c in d.root:
            if isinstance(c, Group):
                self.bbox[c.id] = c.bbox()
        for c in d.root:
            if isinstance(c, Edge):
                self.edge(c)
            else:
                self.node(c, "1", (0, 0))
        cells = "\n        ".join(self.cells)
        return (f'<mxfile host="hvd-diagram" type="device">\n'
                f'  <diagram id="{d.stem}{"-dark" if d.theme == "dark" else ""}" name={quoteattr(d.title or d.stem)}>\n'
                f'    <mxGraphModel grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" '
                f'page="1" pageScale="1" pageWidth="{d.w}" pageHeight="{d.h}" background="{d.v["bg"]}" math="0" '
                f'shadow="0">\n      <root>\n        <mxCell id="0"/>\n        <mxCell id="1" parent="0"/>\n'
                f'        {cells}\n      </root>\n    </mxGraphModel>\n  </diagram>\n</mxfile>\n')


def midpoint(pts):
    """Point halfway along a polyline; draw.io places an edge label's offset relative to it."""
    segs = [((x0, y0), (x1, y1), ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5)
            for (x0, y0), (x1, y1) in zip(pts, pts[1:])]
    half = sum(s[2] for s in segs) / 2
    for (x0, y0), (x1, y1), L in segs:
        if half <= L and L:
            f = half / L
            return (x0 + f * (x1 - x0), y0 + f * (y1 - y0))
        half -= L
    return pts[-1]


def render(d):
    return Writer(d).render()
