# Exhaustive pairwise example

The `design-spec/v3` request supplies two `seek` requirements. Change a
direction to `avoid` to ask for a weak strongest match to that model instead;
this changes the design problem, not just its display.

Two synthetic motifs prefer different two-base sequences, while every candidate
has room for one two-base window. Exhaustive search evaluates all 16 sequences
and returns three distinct candidates, including sequences that balance both scores.

```bash
# Validate the input motifs and search settings without running a search.
motif-balance design examples/synthetic-pairwise/design.yaml --check
# Run the design and save its sequences, matches and scoring inputs.
motif-balance design examples/synthetic-pairwise/design.yaml --out result
# Verify the saved result and print its sequences and motif matches.
motif-balance inspect result
# Create a browser view of the saved candidates and scores.
motif-balance inspect result --format html --out review.html
# Draw the selected motif windows and logos on double-stranded DNA.
motif-balance inspect result --format svg --view candidate --out candidate.svg
```

Open `review.html` to compare the candidates and their scores. Open
`candidate.svg` for a diagram of the selected motif matches, or see the
[example diagram](candidate-review.svg).
