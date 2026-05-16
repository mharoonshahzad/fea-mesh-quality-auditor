from __future__ import annotations

import unittest
from pathlib import Path

from fmqa.reader import read_mesh

ROOT = Path(__file__).resolve().parents[1]


class ReaderTests(unittest.TestCase):
    def test_reads_gmsh_v2_mesh(self) -> None:
        mesh = read_mesh(ROOT / "examples" / "bad_tet_mesh.msh")

        self.assertEqual(len(mesh.nodes), 6)
        self.assertEqual(len(mesh.elements), 2)
        self.assertEqual(mesh.element_type_counts(), {"tet4": 2})

    def test_reads_inp_mesh(self) -> None:
        mesh = read_mesh(ROOT / "examples" / "simple_quad_mesh.inp")

        self.assertEqual(len(mesh.nodes), 4)
        self.assertEqual(mesh.element_type_counts(), {"quad4": 1})


if __name__ == "__main__":
    unittest.main()
