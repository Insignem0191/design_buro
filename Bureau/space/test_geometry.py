"""Run with the bureau Python from either account, no client files required."""
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import geometry as geo


class MetricTests(unittest.TestCase):
    def setUp(self):
        self.doc = json.loads((HERE / "example.json").read_text())
        self.state = self.doc["states"]["day"]

    def test_import_ifc(self):
        import ifcopenshell
        import ifcopenshell.geom
        self.assertEqual(ifcopenshell.file(schema="IFC4").schema,"IFC4")

    def result(self):
        return geo.check(self.doc)

    def test_intermediate_collision(self):
        report = self.result()
        self.assertEqual(report["status"],"review")
        self.assertEqual(report["states"]["day"]["collisions"],[])
        direct, detour = report["moves"]
        self.assertEqual(direct["hits"],["A"])
        self.assertTrue(detour["fits"])
        self.assertEqual(detour["gap_mm"],300)
        self.doc["moves"][0]["alternative"] = False
        self.assertEqual(self.result()["status"],"conflict")

    def test_reserve(self):
        r = self.state["routes"][0]
        self.assertEqual(self.result()["states"]["day"]["routes"][0]["radial_margin_mm"],140)
        r["reserve_each_mm"] = 151
        self.assertEqual(self.result()["status"],"conflict")
        r["path"][1][1] = 3999
        self.assertEqual(self.result()["states"]["day"]["routes"][0]["axis_limit_mm"],2)

    def test_move_end_constraints(self):
        move = self.doc["moves"][1]
        move["offsets"]=[[0,0],[200,0]]
        result = self.result()["moves"][1]
        self.assertTrue(result["sweep_fits"])
        self.assertFalse(result["fits"])
        self.assertEqual(result["end_routes"][0]["radial_margin_mm"],-60)
        move["offsets"]=[[0,0],[0,-2200],[-1000,-2200]]
        self.assertFalse(self.result()["moves"][1]["end_clearances"][0]["fits"])
        move["offsets"]=[[0,0],[0,0]]
        with self.assertRaises(ValueError):
            self.result()

    def test_changing_base(self):
        top = self.state["items"][1]["parts"][0]
        top["z"]=[18,450]
        self.state["items"].append(dict(id="sill",kind="fixed",parts=[
            dict(rect=[1400,2400,50,40],z=[0,12])]))
        self.assertNotIn("sill",self.result()["moves"][1]["hits"])
        top["motion_z"]=[0,450]
        self.assertIn("sill",self.result()["moves"][1]["hits"])
        top["motion_z"]=[21,450]
        with self.assertRaises(ValueError):
            self.result()

    def test_vertical_contact_and_overlap(self):
        part = self.state["items"][2]["parts"][0]
        part["z"]=[900,1020]
        self.assertEqual(self.result()["states"]["day"]["collisions"],[])
        part["z"][0]=899
        self.assertEqual(self.result()["states"]["day"]["collisions"],[["A","C"]])
        part["z"]=[-3,0]
        self.assertEqual(self.result()["states"]["day"]["outside"],["C"])

    def test_room_chain(self):
        self.doc["controls"][0]["segments_mm"][1]=903
        self.assertFalse(self.result()["controls"][0]["fits"])
        self.doc["controls"][0]["segments_mm"][1]=900
        self.doc["room"]["xy"][1]=[3010,0]
        self.assertFalse(self.result()["controls"][0]["fits"])
        self.doc["controls"][1]["target_mm"]=4997
        self.assertTrue(self.result()["controls"][1]["fits"])

    def test_tolerance(self):
        self.assertEqual(geo.compare_extent([380,386,440],[380,380,None],5)["status"],"discrepancy")
        self.assertEqual(geo.compare_extent([380,386,440],[380,380,None],6)["status"],"incomplete")
        self.assertEqual(geo.compare_extent([380,386,440],[380,380,440],6)["status"],"within_tolerance")

    def test_bad_inputs(self):
        for v in ("mm",None,float("nan"),float("inf"),False,-1):
            with self.assertRaises(ValueError):
                geo.number(v,0)
        self.doc["unit"]="cm"
        with self.assertRaises(ValueError):
            self.result()
        self.doc["unit"]="mm"
        self.state["items"][0]["id"]="B"
        with self.assertRaises(ValueError):
            self.result()

    def test_orientation(self):
        self.assertEqual(geo.shape({"rect":[500,0,100,300],"angle":90}).bounds,(200,0,500,100))

    def test_nonrectangular(self):
        self.state["items"][0]["parts"][0]={"xy":[[0,0],[1000,0],[0,1000]],"z":[0,400]}
        self.state["items"][1]["parts"][0]={"rect":[600,600,200,200],"z":[0,400]}
        self.assertEqual(self.result()["states"]["day"]["collisions"],[])
        with self.assertRaises(ValueError):
            geo.contour([[0,0],[2,2],[0,2],[2,0]])

    def test_no_automatic_approval(self):
        self.doc["room"].update(survey_id="trial",checked_by="test")
        self.state["items"][0].update(checked_by="test")
        self.state["items"][1].update(sku="test",variant="test",source="test",checked_by="test")
        self.doc["pending"]=[]
        self.assertEqual(self.result()["status"],"geometry_only")
        self.assertFalse(self.result()["installation_approved"])


if __name__=="__main__":
    unittest.main()
