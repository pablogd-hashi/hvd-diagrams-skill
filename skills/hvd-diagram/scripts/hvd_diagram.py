#!/usr/bin/env python3
"""Build HashiCorp HVD-style diagrams as Figma-ready SVG and editable draw.io from one YAML spec.

    python3 hvd_diagram.py build SPEC.yaml [--format figma|drawio|both] [--theme light|dark|both]
                                           [--out DIR] [--png] [--strict]
    python3 hvd_diagram.py icons [WORD ...]          # search the bundled Flight icons
    python3 hvd_diagram.py check SPEC.yaml           # layout lint only, no files written

Output names: <stem>.svg, <stem>-dark.svg, <stem>.drawio, <stem>-dark.drawio, and with --png
<stem>[-dark].png previews (2x) rendered from the SVG in headless Chromium.

Exit codes: 0 ok, 1 Figma/draw.io safety errors, 2 spec error, 3 layout warnings with --strict.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hvd import core, drawio, lint, svg  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def load(path):
    text = open(path, encoding="utf-8").read()
    if path.endswith(".json"):
        return json.loads(text)
    try:
        import yaml
    except ImportError:
        sys.exit("PyYAML is not installed. Run `pip install pyyaml`, or write the spec as .json.")
    return yaml.safe_load(text)


def build(args):
    try:
        spec = load(args.spec)
        themes = ["light", "dark"] if args.theme == "both" else [args.theme]
        scenes = {t: core.build(spec, t) for t in themes}
    except (KeyError, ValueError, TypeError) as exc:
        print(f"spec error: {exc}", file=sys.stderr)
        return 2
    stem = spec["figure"]["stem"]
    out = args.out or os.path.dirname(os.path.abspath(args.spec))
    os.makedirs(out, exist_ok=True)

    warns = lint.layout(scenes[themes[0]])
    for w in warns:
        print(f"layout: {w}")

    errors, written, pngs = 0, [], []
    for t, d in scenes.items():
        suffix = "-dark" if t == "dark" else ""
        svg_text = svg.render(d)
        labels = lint.svg_labels(svg_text)
        if args.format in ("figma", "both") or args.png:
            for e in lint.figma(svg_text):
                print(f"figma: {stem}{suffix}.svg: {e}")
                errors += 1
            p = os.path.join(out, f"{stem}{suffix}.svg")
            if args.format in ("figma", "both"):
                open(p, "w", encoding="utf-8").write(svg_text)
                written.append(p)
            if args.png:
                if args.format == "drawio":  # preview still comes from the SVG scene
                    p = os.path.join(out, f".{stem}{suffix}.preview.svg")
                    open(p, "w", encoding="utf-8").write(svg_text)
                pngs.append([p, os.path.join(out, f"{stem}{suffix}.png"), 2])
        if args.format in ("drawio", "both"):
            xml = drawio.render(d)
            for e in lint.drawio(xml, labels):
                print(f"drawio: {stem}{suffix}.drawio: {e}")
                errors += 1
            p = os.path.join(out, f"{stem}{suffix}.drawio")
            open(p, "w", encoding="utf-8").write(xml)
            written.append(p)

    if pngs:
        if not shutil.which("node"):
            print("png: node is not installed, previews skipped", file=sys.stderr)
        else:
            r = subprocess.run(["node", os.path.join(HERE, "render_png.js"), json.dumps(pngs)],
                               capture_output=True, text=True)
            if r.returncode:
                print(f"png: preview failed: {r.stderr.strip()[-400:]}", file=sys.stderr)
            else:
                written += [p[1] for p in pngs]
            for p in pngs:
                if os.path.basename(p[0]).startswith("."):
                    os.remove(p[0])

    for p in written:
        print(f"wrote {p}")
    print(f"{len(warns)} layout warning(s), {errors} format error(s)")
    if errors:
        return 1
    return 3 if (warns and args.strict) else 0


def check(args):
    spec = load(args.spec)
    d = core.build(spec, "light")
    warns = lint.layout(d)
    for w in warns:
        print(f"layout: {w}")
    print(f"{len(warns)} layout warning(s)")
    return 0


def icons(args):
    names = core.icon_names()
    words = [w.lower() for w in args.words]
    hits = [k for k in names if all(w in k for w in words)] if words else names
    print("\n".join(hits) if hits else "no match")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("spec")
    b.add_argument("--format", choices=["figma", "drawio", "both"], default="both")
    b.add_argument("--theme", choices=["light", "dark", "both"], default="both")
    b.add_argument("--out")
    b.add_argument("--png", action="store_true", help="render 2x PNG previews (needs node + playwright)")
    b.add_argument("--strict", action="store_true", help="exit 3 when there are layout warnings")
    c = sub.add_parser("check")
    c.add_argument("spec")
    i = sub.add_parser("icons")
    i.add_argument("words", nargs="*")
    a = ap.parse_args()
    sys.exit({"build": build, "check": check, "icons": icons}[a.cmd](a))


if __name__ == "__main__":
    main()
