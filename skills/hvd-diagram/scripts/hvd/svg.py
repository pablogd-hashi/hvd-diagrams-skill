"""Figma-ready SVG writer.

Rules that keep the import editable in Figma (see reference/figma-and-drawio.md):
- Every label is a live <text>, left-aligned at an explicit baseline. No text-anchor, no
  dominant-baseline, no tspan, no letter-spacing. Centred labels are placed with font metrics.
- Every shape sits in a <g id>. Figma uses the id as the layer name.
- No style, filter, mask, clipPath, marker, use, image or gradient. Arrowheads and start circles are
  plain shapes inside the connector group.
"""
from xml.sax.saxutils import escape

from .core import CENTRAL, FONT, MONO, Edge, Group, Icon, Line, Rect, Text, icon_paths

FAMILY = {FONT: "Inter, sans-serif", MONO: "JetBrains Mono, monospace"}


def n(v):
    return f"{v:.2f}".rstrip("0").rstrip(".")


def text(t: Text):
    out = []
    for i, s in enumerate(t.lines):
        x = t.left(s)
        base = t.y + i * t.lh + CENTRAL[t.family] * t.size
        out.append(f'<text x="{n(x)}" y="{n(base)}" font-family="{FAMILY[t.family]}" font-size="{n(t.size)}" '
                   f'font-weight="{t.weight}" fill="{t.color}">{escape(s)}</text>')
    return "".join(out)


def rect(r: Rect):
    dash = f' stroke-dasharray="{r.dash}"' if r.dash else ""
    stroke = f' stroke="{r.stroke}" stroke-width="{n(r.sw)}"' if r.sw and r.stroke != "none" else ""
    if r.shape == "ellipse":
        body = (f'<circle id="{r.id}" cx="{n(r.x + r.w / 2)}" cy="{n(r.y + r.h / 2)}" r="{n(r.w / 2)}" '
                f'fill="{r.fill}"{stroke}/>')
    else:
        body = (f'<rect id="{r.id}" x="{n(r.x)}" y="{n(r.y)}" width="{n(r.w)}" height="{n(r.h)}" rx="{n(r.rx)}" '
                f'fill="{r.fill}"{stroke}{dash}/>')
    if r.label:
        body = f'<g id="{r.id}-group">{body}{text(r.label)}</g>'
    return body


def line(l: Line):
    d = "M" + " L".join(f"{n(x)},{n(y)}" for x, y in l.pts)
    dash = f' stroke-dasharray="{l.dash}"' if l.dash else ""
    return f'<path id="{l.id}" d="{d}" fill="none" stroke="{l.stroke}" stroke-width="{n(l.sw)}"{dash}/>'


def icon(i: Icon):
    s = i.size / 24
    paths = []
    for d, fill, even, op in icon_paths(i.name):
        f = i.color if fill == "currentColor" else fill
        extra = (' fill-rule="evenodd" clip-rule="evenodd"' if even else "") + (f' opacity="{op}"' if op else "")
        paths.append(f'<path d="{d}" fill="{f}"{extra}/>')
    return f'<g id="{i.id}" transform="translate({n(i.x)} {n(i.y)}) scale({s:.4f})">{"".join(paths)}</g>'


def edge(e: Edge):
    d = "M" + " L".join(f"{n(x)},{n(y)}" for x, y in e.pts)
    dash = ' stroke-dasharray="2 4" stroke-linecap="round"' if e.dotted else ""
    out = [f'<path id="{e.id}-line" d="{d}" fill="none" stroke="{e.color}" stroke-width="{n(e.width)}" '
           f'stroke-linejoin="round"{dash}/>']
    if e.arrow:
        (x0, y0), (x1, y1) = e.pts[-2], e.pts[-1]
        L = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        bx, by = x1 - 9 * ux, y1 - 9 * uy
        px, py = -uy * 4.5, ux * 4.5
        out.append(f'<path id="{e.id}-head" d="M{n(x1)},{n(y1)} L{n(bx + px)},{n(by + py)} '
                   f'L{n(bx - px)},{n(by - py)} Z" fill="{e.color}"/>')
    if e.start:
        x0, y0 = e.pts[0]
        out.append(f'<circle id="{e.id}-start" cx="{n(x0)}" cy="{n(y0)}" r="3.5" fill="{e.bg}" '
                   f'stroke="{e.color}" stroke-width="1.5"/>')
    if e.label:
        out.append(text(e.label))
    return f'<g id="{e.id}">{"".join(out)}</g>'


def node(c):
    if isinstance(c, Group):
        return f'<g id="{c.id}">' + "".join(node(k) for k in c.children) + "</g>"
    return {Text: text, Rect: rect, Line: line, Icon: icon, Edge: edge}[type(c)](c)


def render(d):
    body = "\n".join(node(c) for c in d.root)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{d.w}" height="{d.h}" viewBox="0 0 {d.w} {d.h}" '
            f'fill="none">\n<title>{escape(d.title)}</title>\n<desc>{escape(d.alt)}</desc>\n'
            f'<rect id="background" x="0" y="0" width="{d.w}" height="{d.h}" fill="{d.v["bg"]}"/>\n'
            f'{body}\n</svg>\n')
