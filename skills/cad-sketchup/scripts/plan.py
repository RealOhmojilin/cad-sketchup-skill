"""Generate a schematic cut at 1200 mm with visible table top."""
import json
from pathlib import Path
import ezdxf

data = json.loads(Path(__file__).with_name("room.json").read_text(encoding="utf8"))
if data["unit"] != "mm":
    raise ValueError("Expected mm")
out = Path("room.dxf")
if out.exists():
    raise FileExistsError(out)
doc = ezdxf.new("R2010", units=4, setup=True)
ms = doc.modelspace()
doc.layers.add("A-WALL", lineweight=50)
doc.layers.add("I-FURN", lineweight=18)
doc.layers.add("A-DIMS", lineweight=13)
for name,x,y,z,u,v,w in data["boxes"]:
    if not (x<u and y<v and z<w):
        raise ValueError(name)
    if z <= 1200 < w or name == "TableTop":
        layer = "I-FURN" if name=="TableTop" else "A-WALL"
        ms.add_lwpolyline([(x,y),(u,y),(u,v),(x,v)],close=True,dxfattribs={"layer":layer})
for a,b,base,angle in [((0,4000),(6000,4000),(0,4400),0),
                        ((0,0),(0,4000),(-400,0),90),
                        ((1200,0),(2100,0),(1200,-350),0)]:
    ms.add_linear_dim(base=base,p1=a,p2=b,angle=angle,dimstyle="EZDXF",
                      override={"dimscale":50,"dimlfac":1},dxfattribs={"layer":"A-DIMS"}).render()
doc.saveas(out)
q = ezdxf.readfile(out)
audit = q.audit()
dims = sorted(round(e.get_measurement()) for e in q.modelspace().query("DIMENSION"))
if audit.errors or audit.fixes or dims != [900,4000,6000] or q.units != 4 or len(q.modelspace().query("LWPOLYLINE")) != 6:
    raise RuntimeError("Check sample geometry, units and dimensions")
print(out.resolve(), dims)
