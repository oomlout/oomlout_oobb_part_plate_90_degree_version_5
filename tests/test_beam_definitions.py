"""Check the full family, face assignments and beam record invariants."""
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

import yaml

from working_hole_map import diagram
from working_populate import ROOT, definition, definitions, dimensions, hole_map
from working_readmes import fitting


class BeamDefinitionTests(unittest.TestCase):
    def test_complete_family(self):
        beams = definitions()
        self.assertEqual(sorted(p["height"] for p in beams), list(range(3,16)))
        for p in beams:
            n = p["height"]
            d = dimensions(p)
            self.assertEqual((d["length_mm"], d["width_mm"], d["depth_mm"]), (15*n-1, 14, 14))
            self.assertEqual((d["top_m6"], d["side_m6"]), ((n+1)//2, n//2))
            self.assertEqual((d["top_m3"], d["side_m3"]), (n//2, (n-1)//2))
            piece, = p["oobb_details"]["printed_pieces"]
            self.assertEqual((piece["role"], piece["quantity"], piece["slot"]), ("beam",1,1))
            self.assertIn("through the top" if n%2 else "through the side", fitting(p))

    def test_shortest_map(self):
        beam, = definitions(filter="_width_3_height_")
        self.assertEqual([(h["face"],h["size"],h["from_end_mm"]) for h in hole_map(beam)],
                         [("Top","M6",7), ("Top","M3",14.5), ("Side","M6",22),
                          ("Side","M3",29.5), ("Top","M6",37)])

    def test_face_diagram_labels(self):
        for part in definitions():
            tree = ET.fromstring(diagram(part))
            labels = [t.text for t in tree.findall("{*}g/{*}text")]
            for h in hole_map(part):
                self.assertEqual(labels.count(f"{h['from_end_mm']:g}"), 1)

    def test_no_unmatched_or_mislabeled_prints(self):
        with self.assertRaises(ValueError):
            definitions(filter="absent")
        source = next((ROOT/"config/part_details").glob("*_3_height_*/working.yaml"))
        row = yaml.safe_load(source.read_bytes())
        pieces = []
        pieces.append(dict(row["printed_pieces"][0], quantity=2))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/source.parent.name/"working.yaml"
            path.parent.mkdir()
            for key,value in (("width",2), ("thickness",12), ("height",True), ("height",1),
                              ("taxonomy_5","4_height"), ("corner_radius",0), ("corner_radius",8),
                              ("printed_pieces",pieces)):
                with self.subTest(field=key,value=value):
                    path.write_text(yaml.safe_dump(dict(row, **{key:value})), encoding="utf-8")
                    with self.assertRaises(ValueError):
                        definition(path)

    def test_readme_action_forwards_filter(self):
        from unittest.mock import patch
        import action_generate_readmes
        with patch("catalogue.navigation") as publish:
            action_generate_readmes.main(filter="_width_5_height_")
            publish.assert_called_once_with(part_filter="_width_5_height_")
