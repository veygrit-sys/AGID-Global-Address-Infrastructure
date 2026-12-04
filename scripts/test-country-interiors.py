"""Exercise the generator with independent, small polygons and a subpixel enclave."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('interiors', Path(__file__).with_name('build-country-interiors.py'))
atlas = importlib.util.module_from_spec(spec)
spec.loader.exec_module(atlas)


def ring(w, s, e, n):
    return [[w, s], [e, s], [e, n], [w, n], [w, s]]


def unit(code, rings):
    return {'type': 'Feature', 'properties': {'iso': code}, 'geometry': {'type': 'Polygon', 'coordinates': rings}}


class WholeCellCountryTest(unittest.TestCase):
    def test_interiors_overlap_holes_enclaves_and_source_gaps(self):
        atlas.SCALE, atlas.WIDTH, atlas.HEIGHT = 1, 360, 180
        shapes = [
            unit('AA', [ring(0.2, 0.2, 12.1, 12.1), ring(2.2, 2.2, 3.8, 3.8)]),
            unit('BB', [ring(6.6, 6.6, 6.7, 6.7)]),
            unit('BB', [ring(10.4, 4.4, 15.7, 8.7)]),
            unit('XX', [ring(7.3, 1.3, 7.4, 1.4)]),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'units.geojson'
            path.write_text(json.dumps({'type': 'FeatureCollection', 'features': shapes}))
            grid = atlas.political(path, 'iso', None, {'AA': 1, 'BB': 2})
        def cell(lon, lat):
            return int(grid[89 - lat, 180 + lon])
        self.assertEqual(cell(4, 5), 1)    # Full interior of the first feature (FID zero).
        self.assertEqual(cell(13, 6), 2)   # Full interior in the second country.
        for x, y in [(0, 4), (2, 2), (6, 6), (7, 1), (10, 5), (11, 6), (20, 20)]:
            self.assertEqual(cell(x, y), 0, (x, y))

    def test_every_cell_matches_independent_vector_geometry(self):
        atlas.SCALE, atlas.WIDTH, atlas.HEIGHT = 1, 360, 180
        # Exact grid edges, a diagonal through grid corners, a hole and an
        # island in a different hemisphere exercise the scan converter.
        from osgeo import ogr
        import numpy as np
        shape = ogr.CreateGeometryFromWkt(
            'MULTIPOLYGON (((0 0, 10 0, 10 10, 0 0), (5 1, 5 2, 6 2, 6 1, 5 1)), '
            '((-5 -5, -2 -5, -3 -1, -5 -5)))')
        owners = np.zeros((180, 360), dtype=np.uint8)
        edges = np.zeros_like(owners)
        atlas.paint(shape, owners, edges, 1, True)
        for x in range(-7, 13):
            for y in range(-7, 13):
                corners = ring(x, y, x+1, y+1)
                tile = ogr.CreateGeometryFromJson(json.dumps({'type': 'Polygon', 'coordinates': [corners]}))
                whole = shape.Contains(tile) and shape.Boundary().Disjoint(tile)
                self.assertEqual(bool(owners[89-y, x+180] and not edges[89-y, x+180]), whole, (x, y))


if __name__ == '__main__':
    unittest.main()
