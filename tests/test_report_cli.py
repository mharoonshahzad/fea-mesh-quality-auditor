from __future__ import annotations

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from fmqa.cli import main
from fmqa.quality import audit_mesh
from fmqa.reader import read_mesh
from fmqa.report import write_artifacts

ROOT = Path(__file__).resolve().parents[1]


class ReportCLITests(unittest.TestCase):
    def test_writes_artifacts(self) -> None:
        mesh = read_mesh(ROOT / "examples" / "bad_tet_mesh.msh")
        audit = audit_mesh(mesh)
        with tempfile.TemporaryDirectory() as tmpdir:
            artifacts = write_artifacts(audit, tmpdir)

            self.assertTrue(artifacts.report_md.exists())
            self.assertTrue(artifacts.report_html.exists())
            self.assertTrue(artifacts.audit_json.exists())
            self.assertTrue(artifacts.heatmap_vtk.exists())

    def test_cli_inspect(self) -> None:
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            status = main(["inspect", str(ROOT / "examples" / "bad_tet_mesh.msh")])

        self.assertEqual(status, 0)
        self.assertIn("Elements: 2", stdout.getvalue())

    def test_cli_audit_returns_failure_status_for_bad_mesh(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                status = main(
                    [
                        "audit",
                        str(ROOT / "examples" / "bad_tet_mesh.msh"),
                        "--out",
                        tmpdir,
                    ]
                )

            self.assertEqual(status, 2)
            self.assertTrue((Path(tmpdir) / "quality_heatmap.vtk").exists())


if __name__ == "__main__":
    unittest.main()
