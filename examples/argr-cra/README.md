# ArgR and Cra

Design 25-base DNA with matches to the *Escherichia coli* transcription factors
ArgR and Cra. Their profiles span 25 and 14 positions, so matches must overlap
within this length. The [top-level example](../../README.md#try-a-design)
follows design, inspection, collection selection, and sequence expansion at the
command line. The [Python tutorial](../../docs/python-api.md) uses the same models
and request.

The numerical matrices come from **Baumgart et al. (2021), Supplementary Data 2**,
[Persistence and plasticity in bacterial gene regulation](https://doi.org/10.1038/s41592-021-01312-2).
They were inferred from DAP-seq experiments. The `example` command downloads the publisher archive, checks its SHA-256
digest, and prepares these two records. The [source record](../../src/motif_balance/examples/data/argr-cra/SOURCE.json)
identifies the archive members, URL, and checksums. The same record is copied
beside the generated request.

- `inputs/source/` contains the extracted nucleotide probabilities and source backgrounds.
- `inputs/motifs/` contains the prepared models consumed by the design request.
- `design.yaml` fixes the length, requested count, evaluation budget and seed.

To prepare each position, we divide its four source values by their sum to
remove decimal rounding error. We then mix these probabilities with a uniform
prior: `p = (p0 + 0.025) / 1.1`. The scoring background assigns 0.25 to each base.
This gives positive probabilities for every nucleotide. The original background
is retained in the conversion record.

```bash
# Prepare an editable request and its models in a new directory.
uv run motif-balance example argr-cra --out argr-cra
cd argr-cra
uv run motif-balance design design.yaml --check
```

The download is cached under `~/Library/Caches/motif-balance` on macOS or
`~/.cache/motif-balance` on Linux. `XDG_CACHE_HOME` or `--cache` can choose a
location. Cached bytes are checked on reuse; a damaged entry produces an error.
Once cached, this preparation step also works offline.

To prepare and check the inputs from a source checkout, run `prepare_inputs.py`
and `verify_inputs.py`. Use `render_previews.py` to generate the images.

The download writes the source and prepared matrices to your local input folder.
Use a new `--out` directory when rerunning preparation.
