from __future__ import annotations

from collections import defaultdict

from fmqa.geometry import (
    aspect_ratio,
    edge_lengths,
    hex_corner_scaled_jacobians,
    quad_skewness_deg,
    quad_warpage_deg,
    tetra_scaled_jacobian,
    tetra_volume,
    triangle_area,
    triangle_scaled_jacobian,
)
from fmqa.models import (
    DuplicateNodeGroup,
    Element,
    ElementQuality,
    Mesh,
    MeshAudit,
    Point,
    Thresholds,
)

SUPPORTED_TYPES = {"tri3", "quad4", "tet4", "hex8"}


def audit_mesh(mesh: Mesh, thresholds: Thresholds | None = None) -> MeshAudit:
    thresholds = thresholds or Thresholds()
    duplicate_nodes = find_duplicate_nodes(mesh.nodes, thresholds.duplicate_tolerance)
    qualities: list[ElementQuality] = []
    unsupported: list[Element] = []
    warnings = []

    for element in mesh.elements:
        if element.element_type not in SUPPORTED_TYPES:
            unsupported.append(element)
            continue
        try:
            qualities.append(evaluate_element(mesh, element, thresholds))
        except KeyError as exc:
            unsupported.append(element)
            warnings.append(f"Element {element.element_id} references missing node {exc}.")

    return MeshAudit(
        mesh=mesh,
        thresholds=thresholds,
        duplicate_nodes=duplicate_nodes,
        element_qualities=qualities,
        unsupported_elements=unsupported,
        warnings=warnings,
    )


def find_duplicate_nodes(
    nodes: dict[int, Point],
    tolerance: float,
) -> list[DuplicateNodeGroup]:
    buckets: dict[tuple[int, int, int], list[int]] = defaultdict(list)
    for node_id, point in nodes.items():
        key = (
            round(point[0] / tolerance),
            round(point[1] / tolerance),
            round(point[2] / tolerance),
        )
        buckets[key].append(node_id)
    groups = []
    for node_ids in buckets.values():
        if len(node_ids) > 1:
            groups.append(DuplicateNodeGroup(sorted(node_ids), nodes[node_ids[0]]))
    return groups


def evaluate_element(mesh: Mesh, element: Element, thresholds: Thresholds) -> ElementQuality:
    points = [mesh.nodes[node_id] for node_id in element.node_ids]
    if element.element_type == "tri3":
        return _tri_quality(element, points, thresholds)
    if element.element_type == "quad4":
        return _quad_quality(element, points, thresholds)
    if element.element_type == "tet4":
        return _tet_quality(element, points, thresholds)
    if element.element_type == "hex8":
        return _hex_quality(element, points, thresholds)
    raise ValueError(f"Unsupported element type: {element.element_type}")


def _tri_quality(element: Element, points: list[Point], thresholds: Thresholds) -> ElementQuality:
    area = triangle_area(points)
    lengths = edge_lengths(points, [(0, 1), (1, 2), (2, 0)])
    ar = aspect_ratio(lengths)
    scaled = triangle_scaled_jacobian(points)
    issues, suggestions = _surface_issues(area, ar, scaled, None, None, thresholds)
    return _quality(element, ar, scaled, None, area, None, None, None, issues, suggestions)


def _quad_quality(element: Element, points: list[Point], thresholds: Thresholds) -> ElementQuality:
    area = triangle_area([points[0], points[1], points[2]]) + triangle_area(
        [points[0], points[2], points[3]]
    )
    lengths = edge_lengths(points, [(0, 1), (1, 2), (2, 3), (3, 0)])
    ar = aspect_ratio(lengths)
    warpage = quad_warpage_deg(points)
    skewness = quad_skewness_deg(points)
    issues, suggestions = _surface_issues(area, ar, None, warpage, skewness, thresholds)
    return _quality(element, ar, None, None, area, None, skewness, warpage, issues, suggestions)


def _tet_quality(element: Element, points: list[Point], thresholds: Thresholds) -> ElementQuality:
    volume = tetra_volume(points)
    lengths = edge_lengths(points, [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)])
    ar = aspect_ratio(lengths)
    scaled = tetra_scaled_jacobian(points)
    issues, suggestions = _solid_issues(volume, ar, scaled, None, thresholds)
    return _quality(element, ar, scaled, None, None, volume, None, None, issues, suggestions)


def _hex_quality(element: Element, points: list[Point], thresholds: Thresholds) -> ElementQuality:
    lengths = edge_lengths(
        points,
        [
            (0, 1),
            (1, 2),
            (2, 3),
            (3, 0),
            (4, 5),
            (5, 6),
            (6, 7),
            (7, 4),
            (0, 4),
            (1, 5),
            (2, 6),
            (3, 7),
        ],
    )
    ar = aspect_ratio(lengths)
    jacobians = hex_corner_scaled_jacobians(points)
    scaled = min(jacobians) if jacobians else None
    ratio = min(jacobians) / max(jacobians) if jacobians and max(jacobians) > 0 else None
    issues, suggestions = _solid_issues(None, ar, scaled, ratio, thresholds)
    return _quality(element, ar, scaled, ratio, None, None, None, None, issues, suggestions)


def _surface_issues(
    area: float,
    ar: float | None,
    scaled: float | None,
    warpage: float | None,
    skewness: float | None,
    thresholds: Thresholds,
) -> tuple[list[str], list[str]]:
    issues: list[str] = []
    suggestions: list[str] = []
    if area <= thresholds.min_area:
        issues.append("zero_or_tiny_area")
        suggestions.append("Delete collapsed faces and re-mesh the local region.")
    _shape_issues(ar, scaled, None, thresholds, issues, suggestions)
    if warpage is not None and warpage > thresholds.max_warpage_deg:
        issues.append("high_warpage")
        suggestions.append("Split warped quads into triangles or improve surface mesh projection.")
    if skewness is not None and skewness > thresholds.max_skewness_deg:
        issues.append("high_skewness")
        suggestions.append("Improve local sizing or remesh with better quad topology.")
    return issues, suggestions


def _solid_issues(
    volume: float | None,
    ar: float | None,
    scaled: float | None,
    ratio: float | None,
    thresholds: Thresholds,
) -> tuple[list[str], list[str]]:
    issues: list[str] = []
    suggestions: list[str] = []
    if volume is not None and volume <= thresholds.min_volume:
        issues.append("zero_or_tiny_volume")
        suggestions.append("Remove duplicate nodes or collapsed elements and re-mesh.")
    _shape_issues(ar, scaled, ratio, thresholds, issues, suggestions)
    return issues, suggestions


def _shape_issues(
    ar: float | None,
    scaled: float | None,
    ratio: float | None,
    thresholds: Thresholds,
    issues: list[str],
    suggestions: list[str],
) -> None:
    if ar is not None and ar > thresholds.max_aspect_ratio:
        issues.append("high_aspect_ratio")
        suggestions.append("Reduce local mesh stretching or add local sizing controls.")
    if scaled is not None and scaled < thresholds.min_scaled_jacobian:
        issues.append("low_scaled_jacobian")
        suggestions.append("Improve element shape; slivers and inverted elements are likely.")
    if ratio is not None and ratio < thresholds.min_scaled_jacobian:
        issues.append("poor_jacobian_ratio")
        suggestions.append("Improve hexahedral block topology or local smoothing.")


def _quality(
    element: Element,
    aspect: float | None,
    scaled: float | None,
    ratio: float | None,
    area: float | None,
    volume: float | None,
    skewness: float | None,
    warpage: float | None,
    issues: list[str],
    suggestions: list[str],
) -> ElementQuality:
    score_parts = []
    if aspect is not None and aspect > 0:
        score_parts.append(min(1.0, 1.0 / aspect))
    if scaled is not None:
        score_parts.append(max(0.0, min(1.0, scaled)))
    if ratio is not None:
        score_parts.append(max(0.0, min(1.0, ratio)))
    score = min(score_parts) if score_parts else 0.0
    failing_prefixes = ("zero", "low", "poor")
    severity = "fail" if any(issue.startswith(failing_prefixes) for issue in issues) else "ok"
    if severity == "ok" and issues:
        severity = "warning"
    return ElementQuality(
        element_id=element.element_id,
        element_type=element.element_type,
        aspect_ratio=aspect,
        scaled_jacobian=scaled,
        jacobian_ratio=ratio,
        area=area,
        volume=volume,
        skewness_deg=skewness,
        warpage_deg=warpage,
        quality_score=score,
        severity=severity,
        issues=issues,
        suggestions=sorted(set(suggestions)),
    )
