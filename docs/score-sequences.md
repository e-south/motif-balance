# Score an existing sequence

After [preparing the example request](quickstart.md),
use the CLI when you already have a sequence and need the same best-match scoring used during design:

```bash
# Score this 25-base sequence against the request without searching for another sequence.
uv run motif-balance score design.yaml TGCATAATTATGCAGAAGCGATTCA
# Save the same score and motif-match details as a new JSON file.
uv run motif-balance score design.yaml TGCATAATTATGCAGAAGCGATTCA \
  --format json --out score.json
```

The Python verb accepts an already constructed `DesignSpec`. Start with the
[complete Python tutorial](python-api.md) if you do not have one yet:

```python
# Import the models and operations used in this example.
from motif_balance import score

# Score a sequence found in the ArgR/Cra tutorial.
evaluation = score("TGCATAATTATGCAGAAGCGATTCA", spec)

# Print the weakest desired motif match.
print(evaluation.balance_score)
# Print each motif score and whether it is desired or avoided.
for match in evaluation.matches:
    print(match.motif_id, match.spec_direction, match.normalized_score, match.spec_satisfaction)
```

Use exactly `spec.length` bases from A, C, G, and T. You can enter lower- or
uppercase letters, and the result uses uppercase. Invalid DNA raises
`motif_balance.errors.InvalidSequence`. The evaluation records one best match
per motif, using the same tie-breaking rule and balance score as sequence design.

Scoring evaluates only the supplied sequence; it does not generate or select a
portfolio. The saved request's count, seed, search budget and minimum portfolio
distance do not affect its score. Even a count larger than the complete sequence
space does not prevent scoring; `design` still rejects that impossible request.
The `DesignSpec` must satisfy its schema and resource limits, every motif must
fit, and the DNA must match the requested length and alphabet. Use a
`design-spec/v3` request. A motif marked `avoid` contributes one minus its
strongest normalized match score to balance.

`--out` requires a new filename in an existing writable directory.
Scoring stops if the path is already in use or becomes occupied while it runs.

Scores are comparable only under identical motif content and semantic versions.
See [interpreting results](interpreting-results.md) before assigning meaning to
their magnitude.
