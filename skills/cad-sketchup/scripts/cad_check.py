"""Read a finished DXF back: count, measure, find drafting faults, compare versions, make previews.

Every number comes from the file itself, not from the script that drew it. Nothing is modified.
DWG files: convert with acad_convert.py first. Needs ezdxf; "preview" also needs matplotlib.
"""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import re
import sys

import ezdxf
from ezdxf import bbox, disassemble, units
from ezdxf.math import Vec2

LIMIT = 30


def load(path):
    doc = ezdxf.readfile(path)
    return doc, doc.modelspace()


def show(title, rows, limit=LIMIT):
    print(f"{title}: {len(rows)}")
    for row in rows[:limit]:
        print("  " + row)
    if len(rows) > limit:
        print(f"  ... {len(rows)-limit} more, raise --limit to see them")


def at(p):
    return f"({p[0]:.0f}, {p[1]:.0f})"


# ---------- geometry ----------

def ring(e):
    """Closed polyline as points (arcs flattened to 1 unit), or None."""
    points = [Vec2(p) for p in disassemble.make_primitive(e, 1).vertices()]
    closed = e.closed if e.dxftype() == "LWPOLYLINE" else e.is_closed
    return points if closed or len(points) > 3 and points[0].isclose(points[-1], abs_tol=0.5) else None


def is_closed_curve(e):
    points = list(e.flattening(1))
    return len(points) > 3 and points[0].isclose(points[-1], abs_tol=0.5)


def outline(e):
    kind = e.dxftype()
    if kind in ("ELLIPSE", "SPLINE"):
        return [Vec2(p) for p in e.flattening(1)] if is_closed_curve(e) else None
    if kind == "CIRCLE":
        return [Vec2(p) for p in e.flattening(1)]
    return ring(e) if kind in ("LWPOLYLINE", "POLYLINE") else None


def area(points):
    return abs(sum(a.x*b.y - b.x*a.y for a, b in zip(points, points[1:] + points[:1]))) / 2


def anchor(e):
    """Placement point used for spacing: block insert or circle centre."""
    return Vec2(e.dxf.insert if e.dxftype() == "INSERT" else e.dxf.center)


def segments(e):
    """Straight pieces of all linework in e. Blocks, dimensions and leaders are taken apart."""
    for part in disassemble.recursive_decompose([e]):
        if part.dxftype() in ("TEXT", "MTEXT", "ATTRIB", "ATTDEF", "HATCH", "SOLID", "POINT", "WIPEOUT", "IMAGE", "VIEWPORT"):
            continue
        points = [Vec2(p) for p in disassemble.make_primitive(part, 1).vertices()]
        yield from ((a, b) for a, b in zip(points, points[1:]) if not a.isclose(b))


def text_boxes(e):
    """(text, origin, x axis, y axis, width, height) of every text in e. The box is slightly shrunk."""
    for part in disassemble.recursive_decompose([e]):
        if part.dxftype() not in ("TEXT", "MTEXT", "ATTRIB"):
            continue
        text = (part.plain_text() if hasattr(part, "plain_text") else part.dxf.text).strip()
        corners = [Vec2(p) for p in disassemble.make_primitive(part).vertices()][:4]
        if not text or len(corners) < 4:
            continue
        across, up = corners[1]-corners[0], corners[3]-corners[0]
        if across.magnitude < 1e-6 or up.magnitude < 1e-6:
            continue
        x, y = across.normalize(), up.normalize()
        pad = min(across.magnitude, up.magnitude) * .12
        yield text.replace("\n", " "), corners[0] + x*pad + y*pad, x, y, across.magnitude-2*pad, up.magnitude-2*pad


def clip(a, b, box):
    """True if segment a-b passes through the text box."""
    _, origin, x, y, w, h = box
    a, b = a-origin, b-origin
    ax, ay, bx, by = a.dot(x), a.dot(y), b.dot(x), b.dot(y)
    lo, hi = 0.0, 1.0
    for start, delta, size in ((ax, bx-ax, w), (ay, by-ay, h)):
        if abs(delta) < 1e-9:
            if not 0 < start < size:
                return False
            continue
        t0, t1 = sorted((-start/delta, (size-start)/delta))
        lo, hi = max(lo, t0), min(hi, t1)
    return hi-lo > 1e-9


def box_corners(box):
    _, o, x, y, w, h = box
    return [o, o+x*w, o+x*w+y*h, o+y*h]


def crossing(a, b, c, d):
    side = lambda p, q, r: (q-p).det(r-p)
    return side(a, b, c)*side(a, b, d) < 0 and side(c, d, a)*side(c, d, b) < 0


def point_segment(p, a, b):
    d = b-a
    t = max(0, min(1, (p-a).dot(d)/d.dot(d)))
    return p.distance(a+d*t)


# ---------- commands ----------

def cmd_info(args):
    doc, space = load(args.file)
    audit = doc.audit()
    layers, blocks = defaultdict(Counter), Counter()
    for e in space:
        layers[e.dxf.layer][e.dxftype()] += 1
        if e.dxftype() == "INSERT":
            blocks[e.dxf.name] += 1
    box = bbox.extents(space, fast=True)
    data = {
        "file": Path(args.file).name, "dxf_version": doc.acad_release, "units": units.decode(doc.units) or "unitless",
        "extents": [[round(p.x, 1), round(p.y, 1)] for p in (box.extmin, box.extmax)] if box.has_data else None,
        "layers": {k: dict(v) for k, v in sorted(layers.items())}, "blocks": dict(sorted(blocks.items())),
        "layouts": [n for n in doc.layout_names() if n != "Model"],
        "xrefs": [b.name for b in doc.blocks if b.block.is_xref],
        "audit_errors": len(audit.errors), "audit_fixes": len(audit.fixes),
    }
    print(json.dumps(data, ensure_ascii=False, indent=None if args.json else 1))


def cmd_measure(args):
    _, space = load(args.file)
    chosen = [e for e in space if (not args.layer or e.dxf.layer in args.layer) and
              (not args.block or e.dxftype() == "INSERT" and e.dxf.name in args.block)]
    if not chosen:
        raise ValueError("Nothing matches. Run info to see layer and block names.")
    areas = defaultdict(list)
    for e in chosen:
        points = outline(e)
        if points:
            areas[e.dxf.layer].append(area(points))
    for layer, values in sorted(areas.items()):
        listed = ", ".join(f"{v/args.per:.2f}" for v in values[:args.limit])
        print(f"area {layer}: {len(values)} closed outlines, sum {sum(values)/args.per:.2f} m2 [{listed}{', ...' if len(values) > args.limit else ''}]")
    items = [e for e in chosen if e.dxftype() in ("INSERT", "CIRCLE")]
    groups = Counter(e.dxf.name if e.dxftype() == "INSERT" else f"CIRCLE d={2*e.dxf.radius:.0f}" for e in items)
    for name, count in sorted(groups.items()):
        print(f"count {name}: {count}")
    if len(items) > 1:
        points = sorted((anchor(e) for e in items), key=lambda p: p.x)
        best = (math.inf, None, None)
        for i, p in enumerate(points):
            for q in points[i+1:]:
                if q.x-p.x >= best[0]:
                    break
                if p.distance(q) < best[0]:
                    best = (p.distance(q), p, q)
        print(f"min spacing centre to centre: {best[0]:.0f} between {at(best[1])} and {at(best[2])}")
    if args.to:
        lines = [s for e in space if e.dxf.layer in args.to for s in segments(e)]
        if not lines or not items:
            raise ValueError("--to needs linework on that layer and blocks or circles to measure from")
        gap, p = min((min(point_segment(anchor(e), a, b) for a, b in lines), tuple(anchor(e))) for e in items)
        print(f"min distance to {', '.join(args.to)}: {gap:.0f} from {at(p)} (centre, not canopy or outline)")


def shown_number(text):
    match = re.search(r"\d[\d,]*\.?\d*", re.sub(r"\\[A-Za-z][^;\\]*;", "", text))
    return float(match.group().replace(",", "")) if match else None


def cmd_lint(args):
    doc, space = load(args.file)
    found = defaultdict(list)
    if doc.units != units.MM:
        found["units are not mm"].append(units.decode(doc.units) or "unitless")
    boxes, lines, leaders, seen = [], [], [], {}
    for index, e in enumerate(space):
        kind, layer = e.dxftype(), e.dxf.layer
        if layer == "0":
            found["objects on layer 0"].append(kind)
        if e.dxf.get("color", 256) != 256:
            found["colour not ByLayer"].append(f"{kind} on {layer}")
        if kind == "DIMENSION":
            text, real = e.dxf.get("text", ""), e.get_measurement()
            style = e.override()
            if text not in ("", "<>") and "<>" not in text and isinstance(real, (int, float)):
                value = shown_number(text)
                if value is None or abs(value-real) > args.tolerance:
                    found["dimension text differs from geometry"].append(f'"{text}" but measures {real:.1f}')
            if e.dimtype < 2 and not math.isclose(style.get("dimlfac", 1), 1):
                found["dimension scale factor (dimlfac) is not 1"].append(f"{style.get('dimlfac')} at {at(e.dxf.defpoint)}")
        key = signature(e)
        if key in seen and kind != "DIMENSION":
            found["exact duplicates"].append(f"{kind} on {layer}")
        seen[key] = index
        if layer in args.ignore:
            continue
        boxes += [(index, layer, b) for b in text_boxes(e)]
        if kind != "HATCH":
            pieces = [(index, layer, a, b) for a, b in segments(e)]
            lines += pieces
            open_line = kind == "LINE" or kind == "LWPOLYLINE" and not e.closed  # not the dot at the leader's end
            if kind in ("LEADER", "MULTILEADER") or open_line and re.search(args.leader, layer, re.I):
                leaders += pieces
    if boxes:
        size = max(2*max(b[5] for _, _, b in boxes), 1)
        grid = defaultdict(set)
        for n, (_, _, b) in enumerate(boxes):
            corners = box_corners(b)
            xs, ys = [int(p.x//size) for p in corners], [int(p.y//size) for p in corners]
            for cell in ((i, j) for i in range(min(xs), max(xs)+1) for j in range(min(ys), max(ys)+1)):
                grid[cell].add(n)
        hit = set()
        for owner, layer, a, b in lines:
            steps = max(1, math.ceil(a.distance(b)/(size/2)))
            cells = set()
            for k in range(steps+1):
                p = a.lerp(b, k/steps)
                i, j = int(p.x//size), int(p.y//size)
                cells.update((i+u, j+v) for u in (-1, 0, 1) for v in (-1, 0, 1))
            for n in set().union(*(grid[c] for c in cells if c in grid)):
                own, _, box = boxes[n]
                if own != owner and (n, layer) not in hit and clip(a, b, box):
                    hit.add((n, layer))
                    found["lines through text"].append(f'"{box[0][:30]}" at {at(box[1])} crossed by {layer}')
        pairs = {tuple(sorted(p)) for cell in grid.values() for p in ((m, n) for m in cell for n in cell if m < n)}
        for m, n in sorted(pairs):
            p, q = box_corners(boxes[m][2]), box_corners(boxes[n][2])
            if boxes[m][0] != boxes[n][0] and (
                    any(clip(a, b, boxes[n][2]) for a, b in zip(p, p[1:]+p[:1])) or
                    any(clip(a, b, boxes[m][2]) for a, b in zip(q, q[1:]+q[:1]))):
                found["text over text"].append(f'"{boxes[m][2][0][:20]}" and "{boxes[n][2][0][:20]}" at {at(boxes[m][2][1])}')
    done = set()
    for i, (own, _, a, b) in enumerate(leaders):
        for other, _, c, d in leaders[i+1:]:
            if own != other and (own, other) not in done and crossing(a, b, c, d):
                done.add((own, other))
                found["leaders cross"].append(f"near {at(a.lerp(b))}")
    for title, rows in found.items():
        show(title, [f"{t}  x{c}" if c > 1 else t for t, c in Counter(rows).items()], args.limit)
    print("Checked", len(boxes), "texts and", len(lines), "line pieces.",
          "Findings are candidates: look at each place." if found else "No findings. Still look at the drawing.")
    return 1 if found and args.strict else 0


LOOK = ("color", "true_color", "linetype", "start", "end", "center", "radius", "start_angle", "end_angle", "major_axis",
        "ratio", "start_param", "end_param", "insert", "align_point", "rotation", "xscale", "yscale", "height", "char_height",
        "name", "text", "defpoint", "defpoint2", "defpoint3", "defpoint4", "defpoint5", "angle", "location", "pattern_name",
        "vtx0", "vtx1", "vtx2", "vtx3")


def signature(e):
    """What a reader can see: type, layer, colour, geometry to 0.1 unit and text. Stable through a DWG round trip."""
    def tidy(v):
        if hasattr(v, "xyz"):
            v = v.xyz
        if isinstance(v, (tuple, list)):
            return tuple(tidy(c) for c in v)
        return v if isinstance(v, (str, int)) else round(float(v), 1) + 0.0
    kind, data = e.dxftype(), {k: tidy(e.dxf.get(k)) for k in LOOK if e.dxf.hasattr(k)}
    data["color"] = e.dxf.get("color", 256)
    data["linetype"] = e.dxf.get("linetype", "BYLAYER").upper()
    for key, usual in (("rotation", 0), ("angle", 0), ("xscale", 1), ("yscale", 1)):
        if data.get(key) == usual:  # some programs write defaults, others leave them out
            del data[key]
    if kind == "TEXT" and "align_point" in data:
        del data["insert"]  # recalculated from the font by every program
    if kind == "DIMENSION":
        data["text"] = data.get("text") or "<>"
        data.pop("insert", None)
        if e.dxf.dimtype & 128:  # text placed by hand
            data["text_midpoint"] = tidy(e.dxf.text_midpoint)
    elif kind == "LWPOLYLINE":
        data["points"] = [(tidy((p[0], p[1])), round(p[4], 3) + 0.0) for p in e.get_points()] + [e.closed]
    elif kind == "POLYLINE":
        data["points"] = [tidy(v.dxf.location) for v in e.vertices] + [e.is_closed]
    elif kind == "SPLINE":
        data["points"] = [tidy(tuple(p)) for p in e.control_points]
    elif kind == "LEADER":
        data["points"] = [tidy(v) for v in e.vertices]
    elif kind == "HATCH":
        data["points"] = [tidy(tuple(v)) for p in e.paths.rendering_paths() for v in
                          (p.vertices if hasattr(p, "vertices") else [q for edge in p.edges for q in (edge.start_point, edge.end_point)])]
    elif kind == "MTEXT":
        data["text"] = e.text
    elif kind == "INSERT":
        data["attribs"] = [(a.dxf.tag, a.dxf.text) for a in e.attribs]
    return kind, e.dxf.layer, repr(sorted(data.items(), key=lambda kv: kv[0]))


def describe(e):
    box = bbox.extents([e], fast=True)
    where = at(box.center) if box.has_data else ""
    text = e.plain_text() if e.dxftype() in ("TEXT", "MTEXT") else e.dxf.name if e.dxftype() == "INSERT" else ""
    return f"{e.dxftype()} on {e.dxf.layer} {where} {text[:30]}".rstrip()


def cmd_diff(args):
    (old_doc, old), (new_doc, new) = load(args.file), load(args.new)
    def table(space):
        out = defaultdict(list)
        for e in space:
            out[signature(e)].append(e)
        return out
    a, b = table(old), table(new)
    gone = [describe(e) for k, v in a.items() for e in v[len(b.get(k, [])):]]
    added = [describe(e) for k, v in b.items() for e in v[len(a.get(k, [])):]]
    def definitions(doc):
        return {k.name: sorted(map(signature, k)) for k in doc.blocks if k.name[0] not in "*_"}
    p, q = definitions(old_doc), definitions(new_doc)
    blocks = [n for n in sorted(p.keys() | q.keys()) if p.get(n) != q.get(n)]
    show("only in old", gone, args.limit)
    show("only in new", added, args.limit)
    show("changed block definitions", blocks, args.limit)
    print("A moved or edited object appears once in each list.")
    return 1 if args.strict and (gone or added or blocks) else 0


PAPER = {"A4": (297, 210), "A3": (420, 297), "A2": (594, 420), "A1": (841, 594), "A0": (1189, 841)}


def cmd_preview(args):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from ezdxf.addons.drawing import Frontend, RenderContext
    from ezdxf.addons.drawing.config import BackgroundPolicy, ColorPolicy, Configuration
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
    if args.output.exists():
        raise FileExistsError(f"Already exists, choose a new name: {args.output}")
    if args.output.suffix.lower() not in (".png", ".pdf"):
        raise ValueError("Output must be .png or .pdf")
    if args.paper and args.width:
        raise ValueError("Use --width for screen previews or --paper with --scale for true-scale sheets")
    doc, space = load(args.file)
    if args.window:
        x0, y0, x1, y1 = args.window
    else:
        box = bbox.extents(space)
        if not box.has_data:
            raise ValueError("Model space is empty")
        (x0, y0, _), (x1, y1, _) = box.extmin, box.extmax
    w, h = x1-x0, y1-y0
    if w <= 0 or h <= 0:
        raise ValueError("--window needs x0 < x1 and y0 < y1")
    if args.paper:
        pw, ph = PAPER[args.paper]
        if h > w:
            pw, ph = ph, pw
        if w > pw*args.scale or h > ph*args.scale:
            raise ValueError(f"{w:.0f} x {h:.0f} does not fit {args.paper} at 1:{args.scale}")
        cx, cy, w, h = (x0+x1)/2, (y0+y1)/2, pw*args.scale, ph*args.scale
        size, dpi = (pw/25.4, ph/25.4), 200
    else:
        pad = 0 if args.window else max(w, h)*.02
        cx, cy, w, h = (x0+x1)/2, (y0+y1)/2, w+2*pad, h+2*pad
        pixels = args.width or 1200
        size, dpi = (pixels/100, max(1, pixels*h/w)/100), 100
    figure = plt.figure(figsize=size)
    axes = figure.add_axes((0, 0, 1, 1))
    colour = ColorPolicy.BLACK if args.mono else ColorPolicy.COLOR
    config = Configuration(background_policy=BackgroundPolicy.WHITE, color_policy=colour)
    Frontend(RenderContext(doc), MatplotlibBackend(axes, adjust_figure=False), config=config).draw_layout(space, finalize=True)
    axes.set_aspect("auto")
    axes.set_xlim(cx-w/2, cx+w/2)
    axes.set_ylim(cy-h/2, cy+h/2)
    figure.savefig(args.output, dpi=dpi)
    print(args.output.resolve(), f"shows {at((cx-w/2, cy-h/2))} to {at((cx+w/2, cy+h/2))}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    def command(name, run, text):
        p = sub.add_parser(name, help=text, description=text)
        p.add_argument("file", type=Path)
        p.set_defaults(run=run)
        return p

    p = command("info", cmd_info, "Units, extents, layers, block counts, external references, audit")
    p.add_argument("--json", action="store_true", help="One line of JSON")
    p = command("measure", cmd_measure, "Areas, counts, closest spacing, distance to other linework")
    p.add_argument("--layer", nargs="+", help="Only these layers")
    p.add_argument("--block", nargs="+", help="Only these block names")
    p.add_argument("--to", nargs="+", metavar="LAYER", help="Also measure block/circle centres to linework on these layers")
    p.add_argument("--per", type=float, default=1e6, help="Square drawing units per m2 (default 1e6 for mm)")
    p.add_argument("--limit", type=int, default=LIMIT)
    p = command("lint", cmd_lint, "Text on lines, crossing leaders, faked dimensions, duplicates, layer 0")
    p.add_argument("--ignore", nargs="+", default=[], metavar="LAYER", help="Skip these layers in overlap checks")
    p.add_argument("--leader", default="lead|引线", help="Pattern of layer names that hold leaders")
    p.add_argument("--tolerance", type=float, default=1.0, help="Allowed dimension difference")
    p.add_argument("--limit", type=int, default=LIMIT)
    p.add_argument("--strict", action="store_true", help="Exit 1 on findings")
    p = command("diff", cmd_diff, "What was added, removed or changed between two versions")
    p.add_argument("new", type=Path)
    p.add_argument("--limit", type=int, default=LIMIT)
    p.add_argument("--strict", action="store_true", help="Exit 1 on differences")
    p = command("preview", cmd_preview, "PNG or PDF of the model space, whole, zoomed or at true scale")
    p.add_argument("output", type=Path, help="New .png or .pdf")
    p.add_argument("--window", type=float, nargs=4, metavar=("X0", "Y0", "X1", "Y1"), help="Zoom to this area")
    p.add_argument("--width", type=int, help="Pixels (default 1200)")
    p.add_argument("--paper", choices=PAPER, help="Sheet size for a true-scale PDF")
    p.add_argument("--scale", type=float, default=100, help="With --paper: 100 means 1:100")
    p.add_argument("--mono", action="store_true", help="All black")
    args = parser.parse_args()
    try:
        return args.run(args) or 0
    except (OSError, ValueError, ezdxf.DXFError) as exc:
        parser.exit(2, f"{exc}\n")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
