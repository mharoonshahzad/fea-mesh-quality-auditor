# Architecture

```text
mesh file
  -> reader
  -> geometry metrics
  -> quality rules
  -> duplicate-node scan
  -> suggestions
  -> report + VTK heatmap
```

## Modules

- `reader.py`: built-in Gmsh/Abaqus parsers and optional meshio adapter.
- `geometry.py`: vector math and element metrics.
- `quality.py`: thresholds, issue classification, and suggestions.
- `report.py`: Markdown/HTML/JSON/VTK artifact writers.
- `cli.py`: user-facing commands.

The built-in path has no heavy dependency requirement, so CI can test the core
logic without meshio or PyVista. Real users can install `.[full]` for broad
format support and visualization workflows.
