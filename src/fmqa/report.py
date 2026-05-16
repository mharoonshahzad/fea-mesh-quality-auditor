from __future__ import annotations

import html
import json
from datetime import UTC, datetime
from pathlib import Path

from fmqa.models import Artifacts, MeshAudit

VTK_CELL_TYPES = {
    "tri3": 5,
    "quad4": 9,
    "tet4": 10,
    "hex8": 12,
}


def write_artifacts(audit: MeshAudit, output_dir: str | Path) -> Artifacts:
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    artifacts = Artifacts(
        output_dir=output,
        report_md=output / "report.md",
        report_html=output / "report.html",
        audit_json=output / "audit.json",
        heatmap_vtk=output / "quality_heatmap.vtk",
    )
    artifacts.audit_json.write_text(json.dumps(audit.as_dict(), indent=2), encoding="utf-8")
    markdown = render_markdown(audit)
    artifacts.report_md.write_text(markdown, encoding="utf-8")
    artifacts.report_html.write_text(render_html(markdown), encoding="utf-8")
    write_vtk_heatmap(audit, artifacts.heatmap_vtk)
    return artifacts


def render_markdown(audit: MeshAudit) -> str:
    summary = audit.summary()
    generated = datetime.now(tz=UTC).replace(microsecond=0).isoformat()
    lines = [
        "# FEA Mesh Quality Audit",
        "",
        f"Generated: {generated}",
        f"Source: `{audit.mesh.source}`",
        "",
        "## Summary",
        "",
        f"- Nodes: {summary['node_count']}",
        f"- Elements: {summary['element_count']}",
        f"- Audited elements: {summary['audited_element_count']}",
        f"- Unsupported elements: {summary['unsupported_element_count']}",
        f"- Duplicate node groups: {summary['duplicate_node_groups']}",
        f"- Severity counts: {summary['severity_counts']}",
        "",
        "## Element Types",
        "",
    ]
    for element_type, count in audit.mesh.element_type_counts().items():
        lines.append(f"- {element_type}: {count}")

    lines.extend(["", "## Worst Elements", ""])
    worst = sorted(audit.element_qualities, key=lambda item: item.quality_score)[:20]
    if worst:
        for quality in worst:
            issue_text = ", ".join(quality.issues) or "none"
            lines.append(
                f"- Element {quality.element_id} ({quality.element_type}): "
                f"score={_fmt(quality.quality_score)}, aspect={_fmt(quality.aspect_ratio)}, "
                f"scaled_jac={_fmt(quality.scaled_jacobian)}, severity={quality.severity}, "
                f"issues={issue_text}"
            )
    else:
        lines.append("- No supported elements were audited.")

    lines.extend(["", "## Duplicate Nodes", ""])
    if audit.duplicate_nodes:
        for group in audit.duplicate_nodes[:20]:
            lines.append(f"- Nodes {group.node_ids} near {group.representative}")
    else:
        lines.append("- No duplicate nodes detected at the configured tolerance.")

    lines.extend(["", "## Suggestions", ""])
    suggestions = sorted(
        {suggestion for quality in audit.element_qualities for suggestion in quality.suggestions}
    )
    if suggestions:
        lines.extend(f"- {suggestion}" for suggestion in suggestions)
    else:
        lines.append("- No fix suggestions were generated.")

    if audit.warnings:
        lines.extend(["", "## Warnings", ""])
        lines.extend(f"- {warning}" for warning in audit.warnings)

    lines.extend(
        [
            "",
            "## Visualization",
            "",
            "Open `quality_heatmap.vtk` in ParaView or PyVista and color by "
            "`quality_score`, `bad_flag`, `aspect_ratio`, or `scaled_jacobian`.",
            "",
            "## Engineering Guardrail",
            "",
            "This audit is a deterministic screening report. Solver-specific checks, "
            "mesh convergence, and engineering review are still required.",
            "",
        ]
    )
    return "\n".join(lines)


def render_html(markdown: str) -> str:
    body = html.escape(markdown).replace("\n", "<br>\n")
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>FEA Mesh Quality Audit</title>"
        "<style>body{font-family:Arial,sans-serif;max-width:980px;margin:40px auto;"
        "line-height:1.45} code{background:#f2f2f2;padding:2px 4px}</style>"
        "</head><body>"
        f"{body}</body></html>"
    )


def write_vtk_heatmap(audit: MeshAudit, output_file: Path) -> Path:
    node_ids = sorted(audit.mesh.nodes)
    node_index = {node_id: index for index, node_id in enumerate(node_ids)}
    qualities = {quality.element_id: quality for quality in audit.element_qualities}
    supported_elements = [
        element for element in audit.mesh.elements if element.element_type in VTK_CELL_TYPES
    ]

    lines = [
        "# vtk DataFile Version 3.0",
        "FEA mesh quality heatmap",
        "ASCII",
        "DATASET UNSTRUCTURED_GRID",
        f"POINTS {len(node_ids)} float",
    ]
    for node_id in node_ids:
        x, y, z = audit.mesh.nodes[node_id]
        lines.append(f"{x:.12g} {y:.12g} {z:.12g}")

    total_cell_size = sum(len(element.node_ids) + 1 for element in supported_elements)
    lines.append(f"CELLS {len(supported_elements)} {total_cell_size}")
    for element in supported_elements:
        indices = [node_index[node_id] for node_id in element.node_ids]
        lines.append(f"{len(indices)} " + " ".join(str(index) for index in indices))

    lines.append(f"CELL_TYPES {len(supported_elements)}")
    for element in supported_elements:
        lines.append(str(VTK_CELL_TYPES[element.element_type]))

    lines.append(f"CELL_DATA {len(supported_elements)}")
    _write_scalar(
        lines,
        "quality_score",
        [qualities[element.element_id].quality_score for element in supported_elements],
    )
    _write_scalar(
        lines,
        "bad_flag",
        [
            1.0 if qualities[element.element_id].severity == "fail" else 0.0
            for element in supported_elements
        ],
    )
    _write_scalar(
        lines,
        "aspect_ratio",
        [_value(qualities[element.element_id].aspect_ratio) for element in supported_elements],
    )
    _write_scalar(
        lines,
        "scaled_jacobian",
        [_value(qualities[element.element_id].scaled_jacobian) for element in supported_elements],
    )
    output_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return output_file


def _write_scalar(lines: list[str], name: str, values: list[float]) -> None:
    lines.append(f"SCALARS {name} float 1")
    lines.append("LOOKUP_TABLE default")
    lines.extend(f"{value:.12g}" for value in values)


def _value(value: float | None) -> float:
    return -1.0 if value is None else value


def _fmt(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.6g}"
