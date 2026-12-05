# Architecture grouping and ranking

## Use the design's scoring settings

Use the `DesignSpec` that defines how to score your sequences. Supply the
sequences from a verified search result or provide your own list.
The [selection guide](../choose-alternatives.md) demonstrates both.

Only models, directions, length, and strands determine the scores. The
request's seed, evaluator budget, and target count remain recorded context,
not ranking limits or search activity. `select(count)` controls the returned
count. Even an original count that exceeds the complete sequence space does not
prevent ranking a valid supplied pool; trying to generate that impossible
portfolio with `design` still fails.

Use a valid specification with motifs that fit the sequence length.
For ranking, leave `min_distance` unset or set it to zero. Use
[portfolio selection](portfolio-selection.md) for a positive minimum distance,
as in the Python tutorial.

## What counts as an architecture?

Ranking scores each distinct sequence or duplex once. For every motif it
uses the selected best match's position and strand. The two grouping rules
use those same matches.

- `interval_topology` replaces all distinct start/end coordinates by their sorted
  ranks, retaining equal endpoints and each labeled motif's strand. This captures
  order, gap versus touching, crossing overlap, containment and coincidence for
  every motif pair, including sets larger than two. A change of gap size or
  overlap depth within the same relationship stays in one class. Crossing an
  endpoint boundary, even by one base, changes the declared relationship. The
  policy makes no minimum biological effect-size claim.
- `exact_offsets` preserves exact relative center offsets and same/opposite
  strand relationships. It can count single-base spacing changes separately.

Moving the entire arrangement together does not add a class. When both strands
are allowed, a whole-duplex reversal does not add a sequence or architecture
class. Forward-only requests keep reverse-complement sequences distinct. Model identities are
never interchangeable. Class identity and literal sequence identity are separate;
the result retains both `architecture_class` and exact `geometry`.

When both strands are allowed, ranking scores the alphabetically first of the
sequence and its reverse complement. Giving the same duplex in either
orientation therefore yields the same score and the same choice when sites tie.
Ranking uses one best match per motif, including the strongest match for an
unwanted motif.

Each class contributes its highest-balance sequence. Alphabetical sequence
order breaks score ties within and across classes. At each distinct score
cutoff, `quality_steps` includes all classes at that score or higher.
`prefixes` gives one result for each available collection size.

## Read quality and differences separately

| Field on each prefix | Meaning |
| --- | --- |
| `architecture_count` | Number of distinct selected-match architectures included. |
| `minimum_balance` | Weakest representative score in that collection. |
| `mean_sequence_distance` | Mean fraction of differing bases across representative pairs. |
| `mean_selected_footprint_distance` | Mean differing-base fraction within the union of each pair's selected motif footprints. |
| `mean_spacing_distance_nt` | Mean absolute change in motif-pair center separations, in nucleotides. |
| `mean_orientation_difference` | Fraction of motif-pair same/opposite strand relationships that differ, averaged across representatives. |

Pairwise distances are undefined (`None`) for one representative. Sequence
and footprint comparisons use one common orientation, chosen by least
whole-sequence difference, then footprint difference on a tie. Geometry
distances average over all labeled motif pairs, so renaming motifs does not
change them. Two motif orders can be distinct architectures with identical
spacing and relative orientation. Inspect the returned matches as well.

Minimum quality cannot rise as you include more ranked architectures. At a
fixed rank it cannot fall if the supplied pool genuinely expands under the
same scoring and equivalence policy. The distance averages have neither
guarantee. This is quality-first distinct-class selection, not maximum
dispersion or a measurement of all sequence alternatives within each class.

To compare the same representatives in a different order, use
`motif_balance.alternatives.measure_prefixes(ranking, order)`. Supply every
representative's sequence once, in a tuple or list. The function reports the
lowest balance and the sequence, spacing, and strand differences for each
successive collection size. A different order recalculates the distances
under the same limits. Save the sequence order with the results to reproduce them.

## Contract and failure boundaries

The API is `rank_architectures(sequences, spec, *, grouping="exact_offsets", distance_base_budget=10_000_000)`.
`sequences` must be a tuple
or list of uppercase, fixed-length A/C/G/T strings; `spec` must be a
`design-spec/v3` request with at least two specifications. Iterators, mixed
lengths, and unsupported distance constraints are refused.

| Resource | Limit |
| --- | --- |
| Supplied pool | 50,000 records and 10 million bases |
| Scoring | 100 million base operations |
| Distance calculations | 10 million base/pair terms by default |
| Explicit `distance_base_budget` | Up to 500 million terms |
| Representative pairs | 500,000 |
| Prepared motif-pair entries | 250,000 |

Increasing the distance budget does not override the other limits. Oversized requests raise
`ValueError` before distance preparation; no pool is silently truncated.

For `n` representatives, `m` specifications and length `L`, the term estimate is
`n*(n-1)/2 * (L*s + m*(m-1))`, where `s` is 4 for both strands and 2 for forward
only. Preparation needs `n*m*(m-1)/2` entries when `n >= 2`; a singleton prepares
none. The limits cover both the number of comparisons and the data the program
prepares for them. Every pair of representatives is compared. The program
prepares each representative's bases, motif-covered positions, and distances
between sites once and reuses them across comparisons. These limits count
comparison work. Actual run time depends on the machine and input.

The immutable `architecture-ranking/v4` record includes the full specification,
a digest of the sorted supplied sequence multiset, input-record/literal/class
counts, scoring calls, requested distance budget, computed distance-term count,
grouping, representatives, and prefixes. Its validator checks that class keys
agree with actual selected matches and that the recorded distance
work agrees with the representatives and satisfies all three caps.

Duplicate sequences count as separate input records and share a scoring call.
Reverse complements also share a call when reverse-complement equivalence
applies. Ranking scores only the supplied sequences, so `search_evaluations`
is always zero. An empty pool produces an empty ranking.

`select_up_to(count)` returns an immutable `architecture-collection/v1` with the
ranking digest, grouping, requested/available/delivered counts, members, weakest
delivered quality, and `complete` or `insufficient_retained_architectures` status.
It performs no additional scoring or selection search. No sequence-distance
threshold is imposed by either grouping. Positive separation requirements still
belong to the unpruned constrained selector; pruning class winners first would
discard potentially necessary feasible combinations.

Coverage is always `supplied_pool`. A capped search archive can omit useful
architectures, and adding a longer run does not guarantee a nested pool.
Neither the digest nor JSON schema validation independently proves that a
serialized profile represents the original complete pool. Re-run this API
on the retained sequences and trusted specification to reproduce it; a ranking
record is not a verified search bundle or evidence of the original pool's completeness.
See [pair assessment](../pair-assessment.md) to inspect motif conflicts before
search, and [interpretation](../interpreting-results.md#biological-interpretation) before making broader claims.
