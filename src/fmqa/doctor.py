from __future__ import annotations

import importlib.util
from dataclasses import asdict, dataclass


@dataclass
class DependencyStatus:
    name: str
    available: bool
    purpose: str

    def as_dict(self):
        return asdict(self)


def check_dependencies() -> list[DependencyStatus]:
    return [
        _module("meshio", "Broad mesh format support"),
        _module("numpy", "Fast numerical operations for large meshes"),
        _module("pyvista", "Interactive visualization and screenshots"),
    ]


def _module(name: str, purpose: str) -> DependencyStatus:
    return DependencyStatus(
        name=name,
        available=importlib.util.find_spec(name) is not None,
        purpose=purpose,
    )
