# Record search progress

Use `design_observed` to record the best sequence found so far and the sequences
the search is currently exploring. Specify when to save a snapshot and which
scores to record. Request an exact evaluation count to get the best sequence
found by that point. Recording these values leaves the search and returned
sequences unchanged.

Use [playback](playback.md) to display the recorded sequences and scores.

## Explicit Python operation

This complete synthetic example records a search without creating files:

```python
# Import the models and operations used in this example.
from motif_balance import DesignSpec, MotifModel, MotifSpecification
from motif_balance.api import design_observed, read_search_observation
from motif_balance.model.search_observation import ObservationSpec

# Define two motifs and a seven-base search with a fixed evaluation budget.
spec = DesignSpec(
    schema_version="design-spec/v3",
    specifications=tuple(
        MotifSpecification(
            direction="seek",
            motif=MotifModel(
                motif_id=f"synthetic_{word}",
                background=(0.25,) * 4,
                probabilities=tuple(
                    tuple(0.7 if base == preferred else 0.1 for base in "ACGT")
                    for preferred in word
                ),
            ),
        )
        for word in ("AC", "CG")
    ),
    length=7,
    evaluations=127,
    count=1,
    strands="both",
    seed=19,
)
# Run the search while recording chosen score levels and evaluation counts.
portfolio, observation = design_observed(
    spec,
    ObservationSpec(
        max_snapshots=32,
        score_targets=(0.5, 0.8, 0.95),
        incumbent_evaluations=(1, spec.evaluations),
        quality_thresholds=(0.5, 0.8, 0.95),
        max_sequences_per_threshold=64,
    ),
)
# Serialize the observations to portable JSON bytes.
encoded = observation.model_dump_json().encode("utf-8")
# Reload and verify the recorded sequences and scores.
replayed = read_search_observation(encoded)
# Check that the verified record matches the original.
assert replayed == observation
# Collect the exact evaluation counts requested for best-sequence snapshots.
calls = ", ".join(str(row.evaluations) for row in observation.incumbents)
# Print the search budget used and the recorded snapshot counts.
print(f"{observation.evaluation_count} evaluations. Best sequence recorded at: {calls}")
```

Targets above are illustrative model-score thresholds, not biological cutoffs.
The example uses a budget greater than one. Exact incumbent counts must
be distinct, increasing, and no greater than the requested search budget.
Import the observation helpers from `motif_balance.api`. Use a `design-spec/v3`
request.

To compare initialization methods, supply `initialization="independent"` to
both `design` and `design_observed`. Observation remains passive within each
method; changing initialization changes the experiment, not the observation
policy. Independent starts draw every base uniformly from A/C/G/T for each
chain, without requiring distinct sequences or a minimum distance. The default
`"related"` policy retains one origin with small perturbations. Both use eight
starts, or the available evaluator budget if smaller.

`method="greedy"` uses the same starting sequences and records
`greedy_multistart_v1` or `greedy_independent_starts_v1`.
`method="random"` records `uniform_random_v1` and has no chain initialization.
Each method uses the same rules to save sequences that meet score thresholds
and to record the first evaluation at which each target is reached.
Verification repeats the method recorded with the observations and checks
that the results agree. Use `method="exhaustive"` to score every sequence.
That method records `exhaustive_v1`. Annealed, greedy, and random searches
use the requested evaluation budget.
See [methods](../methods.md#explicit-comparison-methods) for the complete policy.

## What is recorded

- Each snapshot has its actual evaluation count, the incumbent evaluation, and
  each current chain's identity and evaluation. Snapshots follow completed
  proposals; four-base resampling can cross the nominal sampling interval.
- Initialization is one snapshot after the starts are evaluated. Complete
  enumeration and uniform random sampling have no search chains and record an
  empty state tuple. Random snapshots record the incumbent, not fictitious moves.
- Target hits are the exact first evaluator-call indices, observed during
  scoring. An unreached target has a null hit, not a zero or a fabricated time.
- `incumbents` records the best sequence found by each evaluation count in
  `incumbent_evaluations`, with its sites and motif scores. This can be partway
  through a step that scores several sequences. If the search finishes before
  the requested count, that entry is null.
- Move counts distinguish attempted, accepted, sequence-changing, improving,
  and decreasing transitions. Improvements refer to the public hard minimum.

The incumbent includes every scored proposal, even one not adopted as a chain
state. Its score cannot decrease. Individual motif scores can decrease while
their minimum improves. Never connect alternating chains into one trajectory.
Temperature controls exploration, not the definition of the objective landscape.

## Alternatives at declared quality

`quality_thresholds` is optional and contains at most 16 unique increasing
scores in [0, 1]. Each threshold means balance **at least** that value; these
sets overlap, rather than partitioning scores into disjoint bins. The caller
declares 1–1,024 retained sequences per threshold (default 64), subject to the
combined size limits below.

For each threshold, save the qualifying sequences with the lowest SHA-256
hashes. Break hash ties by sequence order. Evaluating the same sequence twice
adds to `qualifying_evaluations` each time and counts once in `unique_sequences`.
Each saved row contains the sequence and scores recorded when the search
evaluated it. Recording adds no new evaluations or random draws and leaves
the search decisions unchanged.

`quality_samples` records the threshold, qualifying calls, encountered unique
sequence count, and retained evaluations, including an explicit empty tuple
when nothing qualified. The ordinary elite archive remains unchanged. Complete
coverage means all qualifying **encountered** sequences were retained, never
all possible sequences unless the search itself was exhaustive.

For a small retention check, a threshold of zero and a capacity at least as
large as the evaluator budget retain every distinct encounter, if admitted.
Compare selection from this bounded reference with selection from a smaller
retained pool under the same search request and selector policy. The larger
capacity is explicit and opt-in; it does not change the default retention or
establish that a smaller sample is sufficient for other requests.

To select a differentiated collection, combine `portfolio.manifest.elites`
with the desired `quality_samples` evaluations, deduplicate literal sequences,
then supply those sequences to [portfolio selection](portfolio-selection.md).
Keep generation `count=1` when measuring one search winner against a selected
collection. Selection's `PortfolioPolicy.count` sets the collection size; it
does not change the preceding search. Rescoring and selection cost are separate
from the generation budget. A full collection's weakest score cannot exceed
that same search's best observed score.

Define reverse-complement equivalence, collection size and placement comparison
rules when analyzing the retained sequences. Exact sequences are the retention
unit even under both-strands scoring. Hash retention does not turn a biased
optimizer encounter set into uniform sequence-space samples.

## Limits and verification

Request 2–256 snapshots, up to 32 score targets, and up to 32 evaluation
counts at which to save the best sequence. Before searching, the program
checks the model and estimates how much space the sequences, motif matches,
and other recorded details will use. The finished `search-observation/v4`
record must fit within 64 MiB.

`read_search_observation(bytes)` accepts records up to 64 MiB and reruns the
recorded search to check the snapshots, counts, sequence identifiers,
first target hits, best sequences, and saved samples. Verification takes
another search. The reader reports an error if the format is unsupported
or the results differ.

Save observations separately from the design results. Limit file reads to
64 MiB before passing bytes to the reader. A plot can show the recorded
observations at their actual evaluation counts. The search may have proposed
other sequences or improved the score between those counts.

For ordinary result interpretation, return to [methods](../methods.md) and
[the public contract](public-contract.md).
