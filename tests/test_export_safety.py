import unittest
from math import nan, inf

from ender_plotter_slicer.document import DocumentObject, PlotterDocument
from ender_plotter_slicer.geometry import Point, Polyline
from ender_plotter_slicer.gcode import generate_gcode


def make_document():
    return PlotterDocument(objects=[DocumentObject(local_polylines=[
        Polyline([Point(10, 10), Point(20, 10)])
    ])])


class ExportSafetyTests(unittest.TestCase):
    def test_normal_export(self):
        self.assertIn('G1 X25 Y205', generate_gcode(make_document()).gcode)

    def test_post_transform_work_area(self):
        doc = make_document()
        doc.profile.work_offset_x_mm = 215
        with self.assertRaisesRegex(ValueError, 'outside the configured work area'):
            generate_gcode(doc)

    def test_parking_bounds(self):
        for x in (-1, 221, nan, inf):
            with self.subTest(x=x):
                doc = make_document()
                doc.profile.safe_start_x_mm = x
                with self.assertRaisesRegex(ValueError, 'outside the configured work area'):
                    generate_gcode(doc)

    def test_nonfinite_geometry(self):
        for x in (nan, inf):
            with self.subTest(x=x):
                doc = make_document()
                doc.objects[0].local_polylines[0].points[0].x = x
                with self.assertRaisesRegex(ValueError, 'non-finite coordinates'):
                    generate_gcode(doc)

    def test_invalid_clearance_order(self):
        doc = make_document()
        doc.profile.retract_z_mm = doc.profile.pen_down_z_mm
        with self.assertRaisesRegex(ValueError, 'retract Z'):
            generate_gcode(doc)

    def test_profile_name_cannot_inject_commands(self):
        doc = make_document()
        doc.profile.name = 'test\nM104 S250\rG91'
        lines = generate_gcode(doc).lines
        self.assertNotIn('M104 S250', lines)
        self.assertNotIn('G91\'', lines)
        self.assertIn('; M104 S250', lines)
        self.assertIn('; G91\'', lines)


if __name__ == '__main__':
    unittest.main()
