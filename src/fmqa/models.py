from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

Point = tuple[float, float, float]


@dataclass
class Element:
    element_id: int
    element_type: str
    node_ids: list[int]

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Mesh:
    source: Path
    nodes: dict[int, Point]
    elements: list[Element]
    metadata: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {
            "source": str(self.source),
            "node_count": len(self.nodes),
            "element_count": len(self.elements),
            "element_types": self.element_type_counts(),
            "metadata": self.metadata,
        }

    def element_type_counts(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for element in self.elements:
            counts[element.element_type] = counts.get(element.element_type, 0) + 1
        return dict(sorted(counts.items()))


@dataclass
class Thresholds:
    max_aspect_ratio: float = 8.0
    min_scaled_jacobian: float = 0.2
    min_area: float = 1.0e-12
    min_volume: float = 1.0e-12
    max_warpage_deg: float = 15.0
    max_skewness_deg: float = 45.0
    duplicate_tolerance: float = 1.0e-8

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class DuplicateNodeGroup:
    node_ids: list[int]
    representative: Point

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ElementQuality:
    element_id: int
    element_type: str
    aspect_ratio: float | None
    scaled_jacobian: float | None
    jacobian_ratio: float | None
    area: float | None
    volume: float | None
    skewness_deg: float | None
    warpage_deg: float | None
    quality_score: float
    severity: str
    issues: list[str]
    suggestions: list[str]

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class MeshAudit:
    mesh: Mesh
    thresholds: Thresholds
    duplicate_nodes: list[DuplicateNodeGroup]
    element_qualities: list[ElementQuality]
    unsupported_elements: list[Element]
    warnings: list[str]

    def as_dict(self) -> dict[str, Any]:
        return {
            "mesh": self.mesh.as_dict(),
            "thresholds": self.thresholds.as_dict(),
            "duplicate_nodes": [group.as_dict() for group in self.duplicate_nodes],
            "element_qualities": [quality.as_dict() for quality in self.element_qualities],
            "unsupported_elements": [element.as_dict() for element in self.unsupported_elements],
            "warnings": self.warnings,
            "summary": self.summary(),
        }

    def summary(self) -> dict[str, Any]:
        severity_counts: dict[str, int] = {"ok": 0, "warning": 0, "fail": 0}
        for quality in self.element_qualities:
            severity_counts[quality.severity] = severity_counts.get(quality.severity, 0) + 1
        return {
            "node_count": len(self.mesh.nodes),
            "element_count": len(self.mesh.elements),
            "audited_element_count": len(self.element_qualities),
            "unsupported_element_count": len(self.unsupported_elements),
            "duplicate_node_groups": len(self.duplicate_nodes),
            "severity_counts": severity_counts,
        }


@dataclass
class Artifacts:
    output_dir: Path
    report_md: Path
    report_html: Path
    audit_json: Path
    heatmap_vtk: Path

    def as_dict(self) -> dict[str, str]:
        return {key: str(value) for key, value in asdict(self).items()}
