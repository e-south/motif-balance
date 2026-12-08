# Motif Balance architecture

The [module map](docs/reference/module-map.md) identifies module responsibilities
and permitted imports.

```text
DesignSpec → compile → evaluate → search → select → Portfolio → result bundle
```

Compilation validates the request and prepares log-odds matrices. Scoring returns
immutable sequence evaluations. Search proposes candidates; selection chooses
among completed evaluations. Inspection verifies saved results before projecting
them into figures or tables.

## Dependency direction

Models and constants have no dependency on search, files, or rendering. Formats,
compilation, and scoring use those definitions. The API coordinates search and
selection; artifact handling saves and verifies their records. Inspection and the
CLI call these interfaces instead of reimplementing the method.

Renderers consume validated projections. They do not search, rescore, fetch
models, or read result directories. [Playback](docs/reference/playback.md) derives
frames from recorded observations without changing the search history.

`scripts/check_architecture.py` checks these import boundaries, including relative
imports, and rejects undeclared modules. Update the module map and import checks
when adding a responsibility.

## Integration boundary

Projects that use Motif Balance are responsible for broader data acquisition,
study design, comparisons across runs, and manuscript composition. Exchange
released software and result files rather than import code from another repository
checkout.

[Design contracts](DESIGN.md) · [Reliability](RELIABILITY.md) · [Contributing](CONTRIBUTING.md)
