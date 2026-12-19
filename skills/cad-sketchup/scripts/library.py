"""Build a parameterized reading room from one set of dimensions (mm)."""
import argparse
import json
from pathlib import Path
import shutil


def layout(width, depth, door):
    if not (8000 <= width <= 14000 and 6000 <= depth <= 10000 and 900 <= door <= 2000):
        raise ValueError("Expected width 8000–14000, depth 6000–10000, door 900–2000 mm")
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


def draw(data, path):
    import ezdxf
    doc = ezdxf.new("R2010", setup=True, units=4)
    space = doc.modelspace()
    for name, weight in [("A-WALL", 50), ("A-GLASS", 18), ("I-FURN", 25), ("A-DIMS", 13)]:
        doc.layers.add(name, lineweight=weight)
    for kind, x, y, z, w, h, height, angle in data["items"]:
        if kind in ("Floor", "Lintel") or (kind == "Wall" and z+height <= 1200):
            continue
        layer = {"Wall": "A-WALL", "Glass": "A-GLASS"}.get(kind, "I-FURN")
        attr = {"layer": layer}
        space.add_lwpolyline([(x,y), (x+w,y), (x+w,y+h), (x,y+h)], close=True, dxfattribs=attr)
        if kind == "Chair":
            cy = y+40 if angle == 0 else y+h-40
            space.add_line((x,cy), (x+w,cy), dxfattribs=attr)
    w, h, door = (data[key] for key in ("width", "depth", "door"))
    for p, q, base, rot in [((0,h),(w,h),(0,h+500),0), ((0,0),(0,h),(-500,0),90),
                            (((w-door)/2,0),((w+door)/2,0),(0,-450),0)]:
        space.add_linear_dim(base=base, p1=p, p2=q, angle=rot, dimstyle="EZDXF",
                             override={"dimscale": 50, "dimlfac": 1},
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
    data = layout(args.width, args.depth, args.door)
    out = args.output
    out.mkdir(parents=True, exist_ok=False)
    (out/"library.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    shutil.copyfile(Path(__file__).with_suffix(".rb"), out/"library.rb")
    if not args.su_only:
        draw(data, out/"library.dxf")
    print(out.resolve(), len(data["items"]), "instances")
    print("SketchUp Ruby console:", "load " + json.dumps((out/"library.rb").resolve().as_posix(), ensure_ascii=False))
