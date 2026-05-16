# Contributing

Keep checks deterministic and explainable. Every bad-element flag should map to
a metric, a threshold, and a suggestion an engineer can evaluate.

## Local Checks

```bash
python3 -m unittest discover -s tests
ruff check .
```

## Parser Rules

- Preserve original node and element IDs.
- Keep unsupported element types visible in the report.
- Prefer optional adapters for heavy dependencies.
- Do not silently repair mesh data during audit.
