"""Only run on an empty background scene using the bureau launcher."""
from pathlib import Path
import bpy
import bonsai.tool as tool
import ifcopenshell
import importlib.util
import tempfile

root = Path(__file__).resolve().parents[1]
if not bpy.app.background or bpy.data.filepath or tool.Ifc.get() is not None:
    raise RuntimeError("Run on a disposable default scene with no project")


def load(name, relative):
    file = root / ".agents/skills" / relative
    spec = importlib.util.spec_from_file_location(name, file)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


drawings = load("buro_drawings", "bonsai-drawings/bonsai_drawings.py")
bim = load("buro_bim", "bonsai-project-setup/bonsai_bim_helpers.py")
assert callable(drawings.add_drawing)
assert bim._merge_and_subtract_ranges((0, 4), [(1, 2), (1.5, 3)]) == [(0, 1), (3, 4)]
bim.setup_project(project_name="Bureau QA", schema="IFC4")
walls = bim.create_room_with_mitered_corners([(0, 0), (4, 0), (4, 3), (0, 3)], height=2.7, wall_type_name="WAL100")
assert len(walls) == 4
with tempfile.TemporaryDirectory() as test:
    path = Path(test) / "room.ifc"
    tool.Ifc.get().write(str(path))
    model = ifcopenshell.open(str(path))
    assert model.by_type("IfcProject")[0].Name == "Bureau QA"
    assert len(model.by_type("IfcWall")) == 4 and model.schema == "IFC4"
    print("BIM OK", model.schema, "4 walls", path.stat().st_size, "bytes", flush=True)
