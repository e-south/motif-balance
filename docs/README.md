# Motif Balance documentation

[README introduction and example](../README.md#try-a-design)

## Guides

| Task | Guide |
| --- | --- |
| Start a uv project | [Installation](installation.md) |
| Check a request and compare search methods | [Check and adapt a design](quickstart.md) |
| Prepare count or probability matrices | [Motif models](motif-models.md) |
| Write a design request | [Design specification](design-spec.md) |
| Design from Python | [Python tutorial](python-api.md) |
| Evaluate DNA you already have | [Sequence scoring](score-sequences.md) |
| Select different motif arrangements | [Choose alternatives](choose-alternatives.md) |
| Vary DNA within selected layouts | [Expand sequences](expand-sequences.md) |
| Encode a checked library with ambiguity letters | [Degenerate libraries](diversify-sequences.md) |
| Read scores and saved results | [Interpret results](interpreting-results.md) and [visual inspection](reference/result-inspection.md) |

## Concepts and reference

- [Define balance](concepts.md) and [follow the scoring and search calculations](methods.md).
- [Compare motif preferences before searching](pair-assessment.md).
- [Look up Python operations and CLI arguments](reference/public-contract.md).
- [Record search states](reference/search-observations.md) and [animate them](reference/playback.md).
- [Select a fixed-size set with sequence-separation requirements](reference/portfolio-selection.md).
- [Record the software and runtime used for a search](reference/execution-receipts.md).
- [Try the twelve-model design or reproduce the recorded search](../examples/twelve-motifs/README.md).

## Maintainer documentation

- [Module responsibilities](reference/module-map.md)
- [Contributing](../CONTRIBUTING.md)
- [Release preparation](reference/prerelease.md)
