# Interpret scores and returned sequences

Verify a result with `motif-balance inspect`. The saved files answer different
questions:

| File | Question |
| --- | --- |
| `design.json` | What DNA length, motifs, roles, and search settings were requested? |
| `motifs.json` | Which probability matrices and backgrounds defined the scores? |
| `candidates.tsv` | Which sequences were selected, and how were they ranked? |
| `matches.tsv` | Which position and strand supplied each motif's strongest match? |
| `manifest.json` | Which method, checkpoints, completion state, and file identities belong to this result? |

## Find the limiting requirement

[Balance](concepts.md#one-objective-for-desired-and-unwanted-matches) is the lowest
requirement satisfaction. Seek satisfaction equals normalized match attainment;
avoid satisfaction is one minus the strongest unwanted attainment.
`matches.tsv` records the direction, attainment, and satisfaction separately. A
low balance can reflect a weak desired match or an unwanted match that remains
strong.

For a DNA segment the width of the motif, zero and one on the normalized scale
correspond to the lowest and highest possible raw scores. Motif Balance scores
every window on the requested strands and reports the highest score. A window
that scores zero can still be outscored by another window. With an unequal
nucleotide background, the most probable base can differ from the base with the
highest log-odds score.
[Methods](methods.md#scoring-a-candidate) defines this calculation.

## Understand which sequences were saved and selected

At selected evaluation counts, the search records the highest balance it has
found so far. A balance of one is the highest possible score. If a search tests
only part of the sequence space and stops below one, a better sequence may
remain. The result records the highest-scoring sequence separately because
the requested separation between sequences can exclude it from the final set.

A portfolio is a set of the requested size that meets the requested separation
between sequences. The saved pool contains candidates the search kept for later
selection. An arrangement collection selects representatives with different
site arrangements. [Expansion](expand-sequences.md) finds sequence variants
that keep the exact site positions and strands of a selected layout. Counts
describe the sequences found under the search and selection limits.

If selection reaches its work limit without finding a set, it may still be
possible to meet the request with the saved candidates. Check the reported
status to see whether selection reached a limit or established that the
candidates could not meet the request.

## Biological interpretation

Scores describe agreement with the supplied models, backgrounds, and strand
policy. They are not calibrated binding probabilities or expression predictions.
Shared site coordinates do not establish simultaneous occupancy. Avoidance lowers
the strongest model match as an objective trade-off, rather than guaranteeing
biological specificity. Sequence differences likewise need not imply functional
differences.

Chromatin, cooperativity, construct context, and assay effects require separate
models or experiments. Compare repeated designs under the same model and scoring
rules, and test the returned sequences in the biological context of interest.
