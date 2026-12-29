"""Build a parameterized 12-seat reading room: one set of dimensions (mm) drives both DXF and SketchUp."""
import argparse
import importlib.util
import json
from pathlib import Path
import shutil

CUT = 1200  # plan cut height


def layout(width, depth, door):
    if not (8000 <= width <= 14000 and 6000 <= depth <= 10000 and 900 <= door <= 2000):
        raise ValueError("Expected width 8000-14000, depth 6000-10000, door 900-2000 mm")
    items = []

    def add(kind, x, y, z, w, d, h, angle=0):
        items.append([kind, x, y, z, w, d, h, angle])

    a, b = (width-door)/2, (width+door)/2
    add("Floor", 0, 0, -150, width, depth, 150)
    for x in (0, width-200):
        add("Wall", x, 0, 0, 200, depth, 3300)
    for x in (200, b):
        add("Wall", x, 0, 0, a-200, 200, 3300)
    add("Lintel", a, 0, 2200, door, 200, 1100)
    # Two equal windows with a 400 mm central pier.
    for x in (200, width/2-200, width-600):
        add("Wall", x, depth-200, 0, 400, 200, 3300)
    for x in (600, width/2+200):
        span = width/2-800
        add("Wall", x, depth-200, 0, span, 200, 900)
        add("Glass", x, depth-110, 900, span, 20, 1800)
        add("Lintel", x, depth-200, 2700, span, 200, 600)
    for x in (200, width-500):
        add("Shelf", x, depth/2-1400, 0, 300, 2800, 2000)
    for cx in (width*.28, width*.72):
        add("Table", cx-1200, depth/2-450, 0, 2400, 900, 750)
        for dx in (-800, 0, 800):
            for side in (-1, 1):
                add("Chair", cx+dx-220, depth/2+side*790-220, 0,
                    440, 440, 850, 180 if side == 1 else 0)
    return {"unit": "mm", "width": width, "depth": depth, "door": door, "items": items}


def union(rects):
    """Outlines of touching rectangles (x0, y0, x1, y1) as closed loops without inner seams."""
    xs = sorted({v for r in rects for v in (r[0], r[2])})
    ys = sorted({v for r in rects for v in (r[1], r[3])})
    solid = {(i, j) for i in range(len(xs)-1) for j in range(len(ys)-1)
             if any(r[0] <= xs[i] and xs[i+1] <= r[2] and r[1] <= ys[j] and ys[j+1] <= r[3] for r in rects)}
    edges = {}
    for i, j in solid:  # counter-clockwise cell edges that have no solid neighbour
        for hidden, p, q in (((i, j-1), (i, j), (i+1, j)), ((i+1, j), (i+1, j), (i+1, j+1)),
                             ((i, j+1), (i+1, j+1), (i, j+1)), ((i-1, j), (i, j+1), (i, j))):
            if hidden not in solid:
                edges.setdefault(p, []).append(q)
    loops = []
    while edges:
        start = point = next(iter(edges))
        loop = []
        while True:
            loop.append(point)
            following = edges[point].pop()
            if not edges[point]:
                del edges[point]
            point = following
            if point == start:
                break
        corners = [p for k, p in enumerate(loop)
                   if not (loop[k-1][0] == p[0] == loop[(k+1) % len(loop)][0] or
                           loop[k-1][1] == p[1] == loop[(k+1) % len(loop)][1])]
        loops.append([(xs[i], ys[j]) for i, j in corners])
    return loops


def draw(data, path):
    import ezdxf
    from ezdxf.enums import TextEntityAlignment
    doc = ezdxf.new("R2010", setup=True, units=4)
    doc.header["$LASTSAVEDBY"] = ""
    space = doc.modelspace()
    for name, colour, weight in [("A-WALL", 7, 50), ("A-GLASS", 4, 18), ("I-FURN", 8, 25),
                                 ("A-DIMS", 1, 13), ("A-TEXT", 7, 18)]:
        doc.layers.add(name, color=colour, lineweight=weight)
    doc.styles.add("CN", font="simhei.ttf")
    # Sizes are printed millimetres at 1:50. The ezdxf default style is made for metres.
    doc.dimstyles.add("ROOM-50", dxfattribs={
        "dimscale": 50, "dimlfac": 1, "dimtxt": 3, "dimdec": 0, "dimtad": 1, "dimgap": 1, "dimexo": 2, "dimexe": 1.5,
        "dimtsz": 1.2, "dimasz": 1.2, "dimtxsty": "CN", "dimtih": 0, "dimtoh": 0, "dimzin": 8})
    walls = []
    for kind, x, y, z, w, d, h, angle in data["items"]:
        if kind == "Wall" and z <= CUT < z+h:
            walls.append((x, y, x+w, y+d))
        elif kind in ("Chair", "Table", "Shelf"):
            name = kind.upper()
            if name not in doc.blocks:
                block = doc.blocks.new(name)
                u, v = w/2, d/2
                block.add_lwpolyline([(-u, -v), (u, -v), (u, v), (-u, v)], close=True, dxfattribs={"layer": "I-FURN"})
                if kind == "Chair":
                    block.add_line((-u, 40-v), (u, 40-v), dxfattribs={"layer": "I-FURN"})
            space.add_blockref(name, (x+w/2, y+d/2), dxfattribs={"layer": "I-FURN", "rotation": angle})
        elif kind == "Glass":
            space.add_lwpolyline([(x, y), (x+w, y), (x+w, y+d), (x, y+d)], close=True, dxfattribs={"layer": "A-GLASS"})
            for face in (data["depth"]-200, data["depth"]):  # sill below the cut
                space.add_line((x, face), (x+w, face), dxfattribs={"layer": "A-GLASS"})
    for loop in union(walls):
        space.add_lwpolyline(loop, close=True, dxfattribs={"layer": "A-WALL"})
    w, h, door = (data[key] for key in ("width", "depth", "door"))
    for text, y, size in (("阅览室", 1350, 200), (f"{(w-400)*(h-400)/1e6:.1f} ㎡", 1000, 150)):
        space.add_text(text, height=size, dxfattribs={"layer": "A-TEXT", "style": "CN"}).set_placement(
            (w/2, y), align=TextEntityAlignment.MIDDLE_CENTER)
    for p, q, base, rot in [((0, h), (w, h), (0, h+600), 0), ((0, 0), (0, h), (-600, 0), 90),
                            (((w-door)/2, 0), ((w+door)/2, 0), (0, -600), 0)]:
        space.add_linear_dim(base=base, p1=p, p2=q, angle=rot, dimstyle="ROOM-50",
                             dxfattribs={"layer": "A-DIMS"}).render()
    doc.saveas(path)
    copy = ezdxf.readfile(path)
    audit = copy.audit()
    dims = sorted(e.get_measurement() for e in copy.modelspace().query("DIMENSION"))
    if copy.units != 4 or audit.errors or audit.fixes or dims != sorted([door, h, w]):
        raise ValueError("DXF audit or dimensions failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New output folder")
    for key, value in [("width", 9000), ("depth", 6500), ("door", 1500)]:
        parser.add_argument("--"+key, type=int, default=value)
    parser.add_argument("--su-only", action="store_true", help="Skip DXF and ezdxf dependency")
    args = parser.parse_args()
    out = args.output
    # Check everything first, so a failed run leaves no half-filled folder.
    if not args.su_only and importlib.util.find_spec("ezdxf") is None:
        parser.exit(1, "ezdxf is missing: python -m pip install ezdxf==1.4.5, or use --su-only\n")
    if out.exists():
        parser.exit(1, f"Already exists, choose a new folder: {out}\n")
    try:
        data = layout(args.width, args.depth, args.door)
    except ValueError as exc:
        parser.exit(1, f"{exc}\n")
    out.mkdir(parents=True)
    (out/"library.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    shutil.copyfile(Path(__file__).with_suffix(".rb"), out/"library.rb")
    if not args.su_only:
        draw(data, out/"library.dxf")
    print(out.resolve(), len(data["items"]), "instances")
    print("SketchUp Ruby console:", "load " + json.dumps((out/"library.rb").resolve().as_posix(), ensure_ascii=False))
