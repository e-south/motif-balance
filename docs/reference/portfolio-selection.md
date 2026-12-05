# Select a differentiated portfolio

Use `motif_balance.alternatives.select_portfolio(sequences, spec, policy)` when
you need a fixed number of candidates meeting explicit separation requirements.
It rescans your supplied sequences, then favors the set with the strongest
weakest member. It does not search for new DNA or silently return fewer candidates.

This is separate from generation and [arrangement ranking](../choose-alternatives.md):
do not first discard all but one sequence per architecture. Another member of
the same class may combine better with other candidates.

## Continue from the ArgR/Cra design

Use the `result` directory from the [README example](../../README.md#try-a-design).
Start with the sequences kept in that directory so selection can compare
multiple sequences from the same arrangement.

```python
from motif_balance.artifacts import read_verified_portfolio
from motif_balance.alternatives import select_portfolio, verify_portfolio_selection
from motif_balance.model.selection import PortfolioPolicy

# Reuse the searched DNA length, models, and both-strand scoring policy.
saved = read_verified_portfolio("result")
pool = tuple(item.sequence for item in saved.manifest.elites)

# Ask for two distinct arrangements that also differ at motif-covered bases.
policy = PortfolioPolicy(
    count=2,
    separation="selected_footprint",
    min_distance=0.05,
    equivalence="reverse_complement",
    architectures="distinct",
)
result = select_portfolio(pool, saved.spec, policy)

# Report the weakest selected score and the smallest sequence separation.
assert result.quality is not None and result.minimum_separation is not None
print(f"{result.status}: {result.delivered_count} candidates, weakest balance {result.quality:.3f}")
print(f"Minimum footprint separation: {result.minimum_separation:.3f}")
# Verify the selected sequences and the finite-pool result against the original pool.
assert verify_portfolio_selection(result, pool) == result
```

This returns two candidates with balances **0.855** and **0.801**, and minimum
footprint separation **0.520**. They differ at 52% of the compared positions under
the permitted orientation giving the smaller distance. The requested 0.05 is a
chosen sequence-difference requirement, not a biological cutoff. Here the
selection is optimal within the 256 retained sequences. It does not establish
optimality over unsearched DNA. No sequence search is run or request rewritten.

## Supply sequences and a design request

Supply a tuple or list of uppercase, equal-length A/C/G/T strings and the
original `DesignSpec` with at least two motifs. Set the collection's minimum
separation in `PortfolioPolicy`. In the original request, omit
`min_distance` or set it to zero.

For forward scanning, declare `equivalence="forward"`; for both-strand scanning,
declare `"reverse_complement"`. The latter collapses literal reverse complements
before scoring, using the alphabetically first orientation. The returned
sequence may therefore be the reverse complement of an input. Using one
orientation for scoring also resolves site ties consistently. The input
checksum includes duplicates. When scoring, the selector evaluates each
distinct sequence once under the specified equivalence rule, independent of
input order.

`PortfolioPolicy` requires count, separation, minimum distance, equivalence,
and `architectures="distinct"` or `"unrestricted"`. Its only selector is
`bounded_bottleneck_v1`. Policy identity includes the work limits. Unknown fields,
unknown versions, implicit conversions, and automatic policy fallback are refused.

## Separation and selected architectures

`selected_footprint` compares bases within the union of both candidates' selected
motif footprints. Test each permitted relative orientation and take the smaller
mismatch fraction. Coordinates and footprints are transformed together; they
are not rescanned during distance measurement. Forward wins an exact distance
tie. The returned pair record identifies that orientation.
Threshold comparison allows an absolute numerical tolerance of `1e-12`;
quality ordering itself uses the recorded floating-point scores.

Changes outside both footprints cannot alone satisfy a positive footprint
threshold. This rule is deliberately different from architecture ranking's
whole-sequence-first orientation choice. It is a separation function, not a
proven metric or a measure of functional diversity. `hamming` instead compares
the full fixed-length sequences under the same declared orientation policy.

Distinct architectures use relative selected-site positions and strands after
removing common translation and permitted global reversal. A different
architecture need not have a large spacing difference. Its sites are the
deterministically selected strongest matches, not every tied or possible match.
For avoid specifications these are the strongest unwanted sites.

For two models of widths `w1,w2`, the necessary architecture bound is
`2*L-w1-w2+1` for forward scanning and twice that for both strands. At equal
width and full compression it is two for both strands: demanding four distinct
architectures cannot work. This upper bound is not the attainable count;
palindromes, tied sites, and motif preferences may reduce support further.

## Interpret the selection result

Among feasible full sets, prefer the highest minimum balance, then highest
total balance, then the lexically smallest sorted sequence tuple. Returned
members are ordered by descending balance, with ties in alphabetical sequence
order. The selector can find a set that meets all requirements before it has
enough information to prove that the set is the best available.

| `status` | Meaning |
| --- | --- |
| `optimal` | The selector found the best set among the supplied sequences under the ranking rule above. |
| `feasible` | The set meets every requirement. The work limit was reached before the selector could prove it was the best available. |
| `unresolved` | The work limit was reached before the selector found a set that meets every requirement. |
| `pool_infeasible` | The supplied sequences cannot form a set that meets every requirement. |
| `architecture_bound` | The requested number of distinct arrangements exceeds the placement bound. This check runs before scoring. |

Only `optimal` and `feasible` return sequences. Their `quality` is the weakest
balance in the set. The other statuses return an empty set and `quality=None`.
Separation is undefined for a single sequence. The `optimal` and
`pool_infeasible` statuses refer to the supplied sequences.

## Work and verification

The selector accepts up to 50,000 input records, ten million bases, and
100 million scoring-base operations. Before scoring, it estimates the maximum
work needed to compare sequences and report the selected pairs' distances.
The default distance budget is ten million terms and the maximum is 500 million.
The separate limits of 500,000 pair measurements and 250,000 motif-pair entries
also apply. A request for one sequence or a pool smaller than the requested
count needs no distance calculations.

`work_limit` defaults to one million and accepts positive integers up to that
cap. One unit is a popped traversal state, including pruned and terminal states.
Compatibility uses bounded bitsets rather than a dense float distance matrix.
The search stops exactly at its limit; it does not retry with a larger allowance.
Work bounds are not CPU-instruction counts or runtime guarantees.

The result records the request, selection rules, counts, and work performed.
`input_records` counts all supplied entries. `literal_sequences` counts distinct
DNA strings. `sequence_classes` counts the groups after applying the requested
rule for reverse complements. The selected set includes its arrangement
classes, pairwise distances, lowest balance, and selection status.
`result_digest` and `policy_digest` are checksums for the result and its rules.
`search_evaluations` is zero because selection works from the supplied DNA.

Save the original pool and request. Call
`verify_portfolio_selection(result, pool)` to rescore its sequences and repeat
selection, including the check for optimality within that pool.

To draw a selected sequence and its motif matches, use
[supplied-candidate inspection](result-inspection.md#inspect-a-supplied-candidate).
