from __future__ import annotations

import math

from fmqa.models import Point


def sub(a: Point, b: Point) -> Point:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def dot(a: Point, b: Point) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a: Point, b: Point) -> Point:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def norm(a: Point) -> float:
    return math.sqrt(dot(a, a))


def determinant(a: Point, b: Point, c: Point) -> float:
    return dot(a, cross(b, c))


def distance(a: Point, b: Point) -> float:
    return norm(sub(a, b))


def edge_lengths(points: list[Point], pairs: list[tuple[int, int]]) -> list[float]:
    return [distance(points[i], points[j]) for i, j in pairs]


def aspect_ratio(lengths: list[float]) -> float | None:
    positive = [length for length in lengths if length > 0]
    if not positive:
        return None
    return max(positive) / min(positive)


def triangle_area(points: list[Point]) -> float:
    return 0.5 * norm(cross(sub(points[1], points[0]), sub(points[2], points[0])))


def tetra_volume(points: list[Point]) -> float:
    det = determinant(
        sub(points[1], points[0]),
        sub(points[2], points[0]),
        sub(points[3], points[0]),
    )
    return abs(det) / 6.0


def triangle_scaled_jacobian(points: list[Point]) -> float | None:
    lengths = edge_lengths(points, [(0, 1), (1, 2), (2, 0)])
    denom = sum(length * length for length in lengths)
    if denom == 0:
        return None
    return 4.0 * math.sqrt(3.0) * triangle_area(points) / denom


def tetra_scaled_jacobian(points: list[Point]) -> float | None:
    lengths = edge_lengths(points, [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)])
    max_edge = max(lengths) if lengths else 0.0
    if max_edge == 0:
        return None
    return 6.0 * math.sqrt(2.0) * tetra_volume(points) / (max_edge**3)


def quad_warpage_deg(points: list[Point]) -> float | None:
    normal_a = cross(sub(points[1], points[0]), sub(points[2], points[0]))
    normal_b = cross(sub(points[2], points[0]), sub(points[3], points[0]))
    return angle_deg(normal_a, normal_b)


def quad_skewness_deg(points: list[Point]) -> float | None:
    angles = []
    for index in range(4):
        prev_point = points[(index - 1) % 4]
        current = points[index]
        next_point = points[(index + 1) % 4]
        angle = angle_deg(sub(prev_point, current), sub(next_point, current))
        if angle is not None:
            angles.append(abs(angle - 90.0))
    return max(angles) if angles else None


def hex_corner_scaled_jacobians(points: list[Point]) -> list[float]:
    triples = [
        (0, 1, 3, 4),
        (1, 2, 0, 5),
        (2, 3, 1, 6),
        (3, 0, 2, 7),
        (4, 7, 5, 0),
        (5, 4, 6, 1),
        (6, 5, 7, 2),
        (7, 6, 4, 3),
    ]
    values = []
    for corner, a, b, c in triples:
        va = sub(points[a], points[corner])
        vb = sub(points[b], points[corner])
        vc = sub(points[c], points[corner])
        denom = norm(va) * norm(vb) * norm(vc)
        if denom > 0:
            values.append(abs(determinant(va, vb, vc)) / denom)
    return values


def angle_deg(a: Point, b: Point) -> float | None:
    denom = norm(a) * norm(b)
    if denom == 0:
        return None
    cos_value = max(-1.0, min(1.0, dot(a, b) / denom))
    return math.degrees(math.acos(cos_value))
