# FEA Mesh Quality Auditor

Lint your mesh before you waste compute hours.

FEA Mesh Quality Auditor is a CLI/API that reads common finite-element mesh
files, computes quality metrics, flags risky elements, detects duplicate nodes,
and exports an engineering report plus a VTK heatmap for visualization.

## Quickstart

```bash
cd fea-mesh-quality-auditor
python3 -m venv .venv
source .venv/bin/activate
pip install -e .

mesh-audit inspect examples/bad_tet_mesh.msh
mesh-audit audit examples/bad_tet_mesh.msh --out runs/bad_tet_demo
```

Generated artifacts:

```text
runs/bad_tet_demo/
  audit.json
  report.md
  report.html
  quality_heatmap.vtk
```

Open `quality_heatmap.vtk` in ParaView or PyVista and color by `quality_score`,
`bad_flag`, `aspect_ratio`, or `scaled_jacobian`.

## Supported Inputs

Direct built-in support:

- Gmsh ASCII `.msh` v2
- Abaqus/CalculiX-style `.inp` with `*NODE` and `*ELEMENT`

Optional broad format support:

```bash
pip install -e ".[full]"
```

With `meshio` installed, the reader can ingest many more formats such as VTU,
VTK, Exodus, Medit, Nastran, and others supported by meshio.

## What It Checks

- duplicate and near-duplicate nodes,
- unsupported element types,
- zero-area and zero-volume elements,
- aspect ratio,
- approximate scaled Jacobian,
- Jacobian ratio,
- quadrilateral warpage,
- quadrilateral skewness,
- poor-element counts by severity,
- actionable fix suggestions.

## Commands

```bash
mesh-audit doctor
mesh-audit inspect mesh.msh
mesh-audit audit mesh.msh --out runs/audit_001
mesh-audit audit mesh.inp --out runs/audit_002 --duplicate-tolerance 1e-7
```

## Engineering Guardrails

Mesh quality thresholds are screening rules, not universal truth. Before using
an audit for release decisions, review:

- solver element formulation,
- analysis type,
- material model,
- expected stress gradients,
- contact and nonlinear regions,
- mesh convergence,
- local engineering standards.

The goal is to catch obvious bad meshes early and make quality review
repeatable.

## Development

```bash
python3 -m unittest discover -s tests
ruff check .
```
