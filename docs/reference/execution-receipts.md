# Recorded software environment

To save the software and settings used for a search, run it in an execution
workspace. The workspace includes the design request, the exact package file
(`.whl`), the verified results, and a receipt (`execution-receipt.json`).
The receipt records the Python and
dependency versions, operating system, computer architecture, start and end times,
package checksum, source commit, search method, and evaluation counts.
The receipt is separate from the results.

Install the release wheel into the active environment and keep the file.
Provide its path and source commit when starting the search.

```bash
# Run the request and check that the installed package matches its release wheel.
motif-balance orchestration execute design.yaml \
  --release-artifact /path/to/motif_balance-VERSION-py3-none-any.whl \
  --producer-revision <40-character-commit> \
  --out execution-workspace
```

The command checks the wheel's file checksums and compares its Motif Balance
files with the installed copies before and after the search. It verifies the
complete workspace before saving it. Use a destination that does not yet exist.
Check the source commit against the release record because the command takes
the commit from the argument you supply.

The workspace contains:

```text
execution-workspace.json
execution-receipt.json
inputs/
  design-spec.json
  motif_balance-<version>-<tags>.whl
  SHA256SUMS
bundle/
  design.json
  motifs.json
  candidates.tsv
  matches.tsv
  manifest.json
  candidates.fasta
```

To verify the saved workspace later, use the workspace ID, receipt checksum,
wheel checksum, and source commit recorded separately when the workspace was
created.

```bash
# Check the workspace against the values recorded separately.
motif-balance inspect execution-workspace --source execution \
  --expected-workspace-id <execution-id> \
  --expected-receipt-sha256 <sha256> \
  --expected-release-sha256 <sha256> \
  --expected-producer-revision <40-character-commit>
```

## Keep a verifiable copy

Keep the entire directory as written. Store backups, analysis files, and
optional search observations separately because the verifier checks the
directory's exact file list.

## Supported schemas

Motif Balance verifies `run-manifest/v7`, execution receipt v1, and execution
workspace v1. See the [supported artifact formats](public-contract.md#artifacts)
for what the software reads and writes. For files in any other format, use the
software that wrote them. Keep the exact wheel used for the run so its checksum
can be verified.
