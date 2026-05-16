# Real-World Readiness

FEA Mesh Quality Auditor is ready for first-pass engineering mesh review. It is
not a replacement for solver-specific element checks or mesh convergence.

## Ready For

- pre-solve mesh screening,
- finding duplicate nodes,
- finding zero-volume and sliver elements,
- reporting poor aspect ratio, scaled Jacobian, skewness, and warpage,
- exporting VTK heatmaps for visualization,
- CI checks on generated meshes.

## Not A Replacement For

- solver-native quality checks,
- contact-specific mesh review,
- nonlinear element formulation review,
- local refinement judgment,
- mesh convergence studies,
- engineering sign-off.

## Recommended Workflow

1. Run `mesh-audit audit` before every solver job.
2. Review `report.md` and `quality_heatmap.vtk`.
3. Fix duplicate nodes and zero-volume elements first.
4. Re-mesh high-gradient regions.
5. Run mesh convergence for release-critical results.
