from __future__ import annotations

from pathlib import Path
from typing import Any

from fmqa.models import Element, Mesh

GMSH_TYPES = {
    2: "tri3",
    3: "quad4",
    4: "tet4",
    5: "hex8",
}

INP_TYPES = {
    "S3": "tri3",
    "CPS3": "tri3",
    "CPE3": "tri3",
    "S4": "quad4",
    "CPS4": "quad4",
    "CPE4": "quad4",
    "C3D4": "tet4",
    "C3D8": "hex8",
}


def read_mesh(path: str | Path) -> Mesh:
    source = Path(path)
    if source.suffix.casefold() == ".msh":
        return read_gmsh_v2(source)
    if source.suffix.casefold() == ".inp":
        return read_inp(source)
    meshio_mesh = _read_with_meshio(source)
    if meshio_mesh is not None:
        return meshio_mesh
    raise ValueError(
        f"Unsupported mesh format '{source.suffix}'. Install meshio for broader format support."
    )


def read_gmsh_v2(path: Path) -> Mesh:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    nodes: dict[int, tuple[float, float, float]] = {}
    elements: list[Element] = []
    index = 0
    while index < len(lines):
        line = lines[index].strip()
        if line == "$Nodes":
            count = int(lines[index + 1])
            for raw in lines[index + 2 : index + 2 + count]:
                node_id, x, y, z = raw.split()[:4]
                nodes[int(node_id)] = (float(x), float(y), float(z))
            index += count + 3
            continue
        if line == "$Elements":
            count = int(lines[index + 1])
            for raw in lines[index + 2 : index + 2 + count]:
                parts = raw.split()
                element_id = int(parts[0])
                gmsh_type = int(parts[1])
                tag_count = int(parts[2])
                node_ids = [int(value) for value in parts[3 + tag_count :]]
                element_type = GMSH_TYPES.get(gmsh_type, f"unsupported_gmsh_{gmsh_type}")
                elements.append(Element(element_id, element_type, node_ids))
            index += count + 3
            continue
        index += 1
    return Mesh(path, nodes, elements, metadata={"reader": "gmsh_v2_builtin"})


def read_inp(path: Path) -> Mesh:
    nodes: dict[int, tuple[float, float, float]] = {}
    elements: list[Element] = []
    mode: str | None = None
    current_type = "unsupported_inp"

    for raw_line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("**"):
            continue
        if line.startswith("*"):
            keyword = line.upper()
            if keyword.startswith("*NODE"):
                mode = "node"
            elif keyword.startswith("*ELEMENT"):
                mode = "element"
                current_type = _inp_element_type(keyword)
            else:
                mode = None
            continue
        parts = [part.strip() for part in line.split(",") if part.strip()]
        if mode == "node" and len(parts) >= 4:
            nodes[int(parts[0])] = (float(parts[1]), float(parts[2]), float(parts[3]))
        elif mode == "element" and len(parts) >= 2:
            elements.append(
                Element(int(parts[0]), current_type, [int(value) for value in parts[1:]])
            )

    return Mesh(path, nodes, elements, metadata={"reader": "inp_builtin"})


def _inp_element_type(keyword: str) -> str:
    for token in keyword.split(","):
        token = token.strip()
        if token.startswith("TYPE="):
            raw_type = token.split("=", 1)[1].strip().upper()
            return INP_TYPES.get(raw_type, f"unsupported_inp_{raw_type}")
    return "unsupported_inp"


def _read_with_meshio(path: Path) -> Mesh | None:
    try:
        import meshio
    except ImportError:
        return None

    raw = meshio.read(path)
    nodes = {index + 1: _point_tuple(point) for index, point in enumerate(raw.points)}
    elements: list[Element] = []
    element_id = 1
    type_map = {"triangle": "tri3", "quad": "quad4", "tetra": "tet4", "hexahedron": "hex8"}
    for block in raw.cells:
        element_type = type_map.get(block.type, f"unsupported_meshio_{block.type}")
        for connectivity in block.data:
            elements.append(
                Element(
                    element_id=element_id,
                    element_type=element_type,
                    node_ids=[int(index) + 1 for index in connectivity],
                )
            )
            element_id += 1
    return Mesh(path, nodes, elements, metadata={"reader": "meshio"})


def _point_tuple(point: Any) -> tuple[float, float, float]:
    values = list(point)
    while len(values) < 3:
        values.append(0.0)
    return (float(values[0]), float(values[1]), float(values[2]))
