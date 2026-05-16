from __future__ import annotations

import unittest
from pathlib import Path

from fmqa.quality import audit_mesh
from fmqa.reader import read_mesh

ROOT = Path(__file__).resolve().parents[1]


class QualityTests(unittest.TestCase):
    def test_flags_bad_tet_mesh(self) -> None:
        mesh = read_mesh(ROOT / "examples" / "bad_tet_mesh.msh")
        audit = audit_mesh(mesh)

        self.assertEqual(len(audit.duplicate_nodes), 1)
        self.assertEqual(len(audit.element_qualities), 2)
        self.assertTrue(any(quality.severity == "fail" for quality in audit.element_qualities))
        self.assertGreater(audit.summary()["severity_counts"]["fail"], 0)

    def test_audits_quad_warpage(self) -> None:
        mesh = read_mesh(ROOT / "examples" / "simple_quad_mesh.inp")
        audit = audit_mesh(mesh)

        self.assertEqual(len(audit.element_qualities), 1)
        self.assertIsNotNone(audit.element_qualities[0].warpage_deg)


if __name__ == "__main__":
    unittest.main()
