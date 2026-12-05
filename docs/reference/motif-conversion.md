# Motif conversion records

Motif Balance recognizes four named conversion methods across two schema
versions:

| Method | Use |
| --- | --- |
| `count_matrix_sqrt_n_background_prior_v1` | Convert JASPAR counts to a `motif-conversion/v2` record with a background-weighted prior of `sqrt(N_i)` at each position. |
| `jaspar_counts_to_probabilities_v1` | Read records that specify a caller-supplied probability-mixture weight. |
| `probability_matrix_prior_mixture_v1` | Record how zero probabilities in a source matrix were adjusted before scoring. |
| `probability_matrix_target_background_v1` | `motif-conversion/v2`; record the source-declared background separately from an explicit target background used for regularization and scoring. |

Convert JASPAR counts to probabilities with an explicit background before using
`design`. For observed count `n[i,b]`, column count
`N[i]`, and background `q[b]`, the conversion uses the position-specific prior
`alpha[i] = sqrt(N[i])` and
`(n[i,b] + alpha[i]*q[b]) / (N[i] + alpha[i])`:

```bash
# Convert source counts into a probability model with an explicit background.
motif-balance motif prepare examples/formats/synthetic.jaspar \
  --motif-id regulator_a \
  --background 0.25,0.25,0.25,0.25 \
  --out regulator-a.yaml
```

The probability values alone do not specify a sample size. For a probability
matrix, record the source motif and a positive prior weight `a` used in
`(p + a*q) / (1 + a)`. Motif Balance checks those fields when it reads the motif
file. Supply the source and choose the prior weight before loading the motif.
When scoring uses a specified target background, the v2 record keeps both
the source and target backgrounds and the policy `explicit_target_background_v1`.
Motif Balance requires the model's scoring background to equal that declared
target; disagreement fails before compilation or scoring.

A converted file records the source filename, checksum, and conversion method.
Count conversion records the observed count, prior weight, and denominator at
each position. Probability conversion records the chosen prior weight. When
Motif Balance reads the file, it records the converted file's own checksum and
filename in `canonical_file_digest` and `canonical_file_name`. The search
scores sequences against the resulting probabilities.

Return to [motif inputs](../motif-models.md).
