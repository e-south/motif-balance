# Bounded pairwise search example

Search for eight distinct 12-base sequences satisfying two synthetic `seek`
requirements. Simulated annealing evaluates up to 4,096 candidates.

```bash
# Validate the input motifs and search settings without running a search.
uv run motif-balance design examples/production-pairwise/design.yaml --check
# Run the design and save its sequences, matches and scoring inputs.
uv run motif-balance design examples/production-pairwise/design.yaml --out motif-pair-result
# Verify the saved result and print its sequences and motif matches.
uv run motif-balance inspect motif-pair-result
# Plot the recorded best scores over the search.
uv run motif-balance inspect motif-pair-result \
  --format svg --view search --out motif-pair-search.svg
```

Run from an installed checkout as described in the [quickstart](../../docs/quickstart.md).
Choose new output paths. The number of sequences returned tells you whether the
search filled the request. The SVG shows the best score found at the recorded
evaluation counts.

Use the [four-motif example](../synthetic-multimotif/README.md) to add requirements.
To save the precise software version and package file used in a run, use an
[execution workspace](../../docs/reference/execution-receipts.md).
