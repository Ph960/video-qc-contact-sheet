import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from video_qc_contact_sheet import frame_timestamps, grid_shape


class FrameTimestampsTest(unittest.TestCase):
    def test_evenly_spread_at_slice_centres(self):
        self.assertEqual(frame_timestamps(12.0, 4), [1.5, 4.5, 7.5, 10.5])

    def test_single_frame_is_midpoint(self):
        self.assertEqual(frame_timestamps(10.0, 1), [5.0])

    def test_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            frame_timestamps(0, 4)
        with self.assertRaises(ValueError):
            frame_timestamps(10.0, 0)


class GridShapeTest(unittest.TestCase):
    def test_near_square_by_default(self):
        self.assertEqual(grid_shape(12, None), (4, 3))
        self.assertEqual(grid_shape(9, None), (3, 3))

    def test_explicit_cols(self):
        self.assertEqual(grid_shape(10, 3), (3, 4))

    def test_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            grid_shape(0, None)
        with self.assertRaises(ValueError):
            grid_shape(4, 0)


if __name__ == "__main__":
    unittest.main()
