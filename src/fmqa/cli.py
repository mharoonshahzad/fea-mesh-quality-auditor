from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from fmqa.doctor import check_dependencies
from fmqa.models import Thresholds
from fmqa.quality import audit_mesh
from fmqa.reader import read_mesh
from fmqa.report import write_artifacts


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "doctor":
            return _doctor(args)
        if args.command == "inspect":
            return _inspect(args)
        if args.command == "audit":
            return _audit(args)
        parser.print_help()
        return 2
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mesh-audit",
        description="Audit FEA mesh quality before solver runs.",
    )
    subcommands = parser.add_subparsers(dest="command")

    doctor = subcommands.add_parser("doctor", help="Check optional mesh dependencies.")
    doctor.add_argument("--json", action="store_true")

    inspect = subcommands.add_parser("inspect", help="Inspect mesh counts and element types.")
    inspect.add_argument("mesh", type=Path)
    inspect.add_argument("--json", action="store_true")

    audit = subcommands.add_parser("audit", help="Run mesh quality audit and write artifacts.")
    audit.add_argument("mesh", type=Path)
    audit.add_argument("--out", type=Path, required=True)
    audit.add_argument("--max-aspect-ratio", type=float, default=8.0)
    audit.add_argument("--min-scaled-jacobian", type=float, default=0.2)
    audit.add_argument("--max-warpage-deg", type=float, default=15.0)
    audit.add_argument("--max-skewness-deg", type=float, default=45.0)
    audit.add_argument("--duplicate-tolerance", type=float, default=1.0e-8)
    audit.add_argument("--json", action="store_true")
    return parser


def _doctor(args: argparse.Namespace) -> int:
    statuses = check_dependencies()
    if args.json:
        print(json.dumps([status.as_dict() for status in statuses], indent=2))
    else:
        for status in statuses:
            marker = "ok" if status.available else "missing"
            print(f"{marker:7} {status.name}: {status.purpose}")
    return 0


def _inspect(args: argparse.Namespace) -> int:
    mesh = read_mesh(args.mesh)
    if args.json:
        print(json.dumps(mesh.as_dict(), indent=2))
    else:
        print(f"Source: {mesh.source}")
        print(f"Nodes: {len(mesh.nodes)}")
        print(f"Elements: {len(mesh.elements)}")
        print("Element types:")
        for element_type, count in mesh.element_type_counts().items():
            print(f"- {element_type}: {count}")
    return 0


def _audit(args: argparse.Namespace) -> int:
    mesh = read_mesh(args.mesh)
    thresholds = Thresholds(
        max_aspect_ratio=args.max_aspect_ratio,
        min_scaled_jacobian=args.min_scaled_jacobian,
        max_warpage_deg=args.max_warpage_deg,
        max_skewness_deg=args.max_skewness_deg,
        duplicate_tolerance=args.duplicate_tolerance,
    )
    audit = audit_mesh(mesh, thresholds)
    artifacts = write_artifacts(audit, args.out)
    if args.json:
        print(json.dumps({"audit": audit.as_dict(), "artifacts": artifacts.as_dict()}, indent=2))
    else:
        summary = audit.summary()
        print(f"Audited: {args.mesh}")
        print(f"Elements: {summary['element_count']}")
        print(f"Failures: {summary['severity_counts'].get('fail', 0)}")
        print(f"Warnings: {summary['severity_counts'].get('warning', 0)}")
        print(f"Duplicate node groups: {summary['duplicate_node_groups']}")
        print(f"Report: {artifacts.report_md}")
        print(f"Heatmap: {artifacts.heatmap_vtk}")
    return 2 if audit.summary()["severity_counts"].get("fail", 0) else 0


if __name__ == "__main__":
    raise SystemExit(main())
