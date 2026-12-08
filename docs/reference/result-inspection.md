# Result inspection

`inspect` reads a saved result and recalculates its motif matches and scores.
Choose text to read the results, JSON (`motif-balance.result-inspection/v5`)
to use them in code, or SVG, PNG, or HTML to view them. Every format uses the
same checked values. The command verifies a fixed copy of the input files.
Save visual exports outside the result directory.

## Choose one output

```bash
# Verify the saved result and print its sequences and motif matches.
motif-balance inspect result/

# Export the verified scores and match geometry as JSON.
motif-balance inspect result/ --format json

# Save a compact molecular image (requires the visualization extra).
motif-balance inspect result/ --format png --out candidate.png

# Draw candidate 3 and save a record identifying the inputs used.
motif-balance inspect result/ \
  --format svg --view candidate --candidate 3 \
  --out candidate-003.svg \
  --receipt-out candidate-003.receipt.json
# Plot the selected candidates together for comparison.
motif-balance inspect result/ \
  --format svg --view portfolio --out portfolio.svg
# Plot the recorded best scores over the search.
motif-balance inspect result/ \
  --format svg --view search --out search.svg

# Create a browser view containing the candidate, collection and search plots.
motif-balance inspect result/ --format html --out result-review.html
```

HTML, SVG, and PNG require a new output path outside the inspected result.
The exported files are self-contained and use neither scripts nor remote resources.

All labels, sequence letters, and numeric text use Arial. Information-logo letters use outlined
Arial Bold letterforms with exact information heights, independent of installed
fonts. Labels and sequence letters remain text; Arial must be installed on the
export host, and publication PDFs should embed it rather than substitute a
different family.

The SVG includes its dimensions and `viewBox`. Named groups
let you select parts of the figure in a drawing program.

To record which checked result, candidate, and scores an SVG shows, add
`--receipt-out` when saving a candidate SVG with `--out`. This separate file
names the result and candidate and gives checksums for the SVG, match details,
and drawing code. It records the package versions used to produce the result and
draw the SVG. For a saved execution folder, it also gives the package filename,
its checksum, and the source commit.

## Inspect a collection

```bash
# Draw the layouts returned by collect, or select one by its rank.
motif-balance inspect collection.json --format png --out arrangements.png
motif-balance inspect collection.json --candidate 2 --format svg --out second.svg
```

A collection file carries its models and selected sequences. Inspection rechecks
all displayed scores and sites using those models. Text, JSON, HTML, SVG, and
PNG outputs are available without the original search bundle. This check does
not establish the origin or completeness of the search pool. Use a saved result
directory with `--expected-bundle-id` or `--receipt-out`.

PNG uses the compact molecular view at 1,800 pixels wide. Set `--width` between
400 and 4,096 pixels to adjust resolution. Images above 24 million pixels are
refused; select one member or reduce the width. Collection drawings are also
limited to 24 members and the shared SVG byte limit. A candidate SVG uses the full
view by default; add `--compact` for the molecule and scores alone. Full HTML
inspection retains the detailed score and search tables.

Compact drawings align site windows with their DNA columns. Logos grow away
from the corresponding strand, with each bit scale beside its motif. Names and
scores identify the models independently of color. The rounded background has
transparent corners, so the PNG can sit on light or dark pages.

From Python, `inspect_collection(report)` returns one `CandidateInspection` per
selected member. Use `candidate_rank=2` for one member, and
`render_collection_svg(members)` from `motif_balance.inspection.render.collection`
to draw them together.

## Inspect a supplied candidate

To draw a candidate from the sequences evaluated during search, use the Python API
`inspect_candidate(candidate: Candidate, spec: DesignSpec) -> CandidateInspection`
from `motif_balance.inspection`. Pass the `design-spec/v3` request with its models.
The [alternative-selection guide](../choose-alternatives.md) includes a runnable
example.

The function checks the models and evaluates the supplied sequence once using
the request's scoring settings. The stored coordinates, strands, scores, and
constraint status must agree with that evaluation. The candidate ID must
match its sequence. This check works on one sequence at a time.

The `motif-balance.candidate-inspection/v2` record contains the scoring settings,
models, and checked candidate details, with
`rank_scope="caller_supplied_order"` and `validation_scope="score_replay"`.
Serialize it with `model_dump_json()`. Pass it to the same
`render_candidate_svg` used for result review. Without an explicit
`candidate_rank`, this route renders the supplied rank; result review still
defaults to portfolio rank 1. A mismatching or non-positive/non-integer selector
fails. The candidate drawing uses the same fonts and size limits as result review.

Inspection verifies the sequence's score and matches using the supplied
models. Keep the original model files and search results if you need to verify
the sequence's origin or rank. Use `ResultInspection` for portfolio and
search views or to record which verified result produced an SVG.

## Read the result

In the HTML report, use **Portfolio balance** to compare the returned sequences.
Use **Selected candidate** to see the motif matches, positions, strands, and
bases behind its scores. The review shows whether the best sequence found was
selected, and its rank if it was.

The result reports whether the search found the requested number of sequences
and why it stopped. Inspection checks the saved files and recalculates the
motif matches and scores.

The candidate diagram uses `motif-balance.candidate-duplex/v2`. The same layout
shows the sequence and its motif matches whether you inspect a saved result
or supply a sequence to score.

For uniform-background models, the candidate view shows each supplied motif as
a coordinate-aligned 0–2 bit information logo over its selected match and shows
the supplied sequence 5′→3′ with its coordinate-aligned complement 3′→5′.

The observed base in each logo column uses the motif's categorical color;
unobserved alternatives remain gray. Each selected window has a solid motif-colored
fill and white bases on the same coordinate grid and at the same font size as
the duplex.

Forward logos and matches appear above the
primary strand and reverse logos and matches below the complement. Limiting
motifs use an explicit bracket and label. Seek/avoid labels communicate direction
without relying on color alone.

Exact observed-base signed log-likelihood contributions remain in the JSON and
HTML inspection, not as a second numeric grid in the molecular SVG.

Each logo column has information height `2 − H(p)` bits; its base letters have heights
`p(base) × (2 − H(p))`. Uniform columns have zero height, without artificial
minimum-size letters. These heights are not LLRs or binding probabilities.

Renderers use the projected matrix, coordinates, strand, and support records; they do not rescan a motif or
recompute a score.

Candidate SVG export fails clearly for a nonuniform scoring
background because a 0–2 bit logo would imply the uniform-background convention;
text and JSON inspection remain available.

The HTML report lists the base probabilities for each motif position in an
accessible table alongside the logo.

Shared coordinates are a union of positions covered by more than one representative
window, not evidence of simultaneous occupancy.

More than 32 selected matches
fails explicitly instead of silently exporting an incomplete molecular view;
use JSON for the complete records. No lane is dropped to fit a page.

For directional results, every model carries a seek/avoid direction and a
satisfaction. The weakest satisfaction limits balance; avoid satisfaction is
one minus the strongest scanned attainment. A strong unwanted match therefore
reduces balance rather than disappearing from the review.

In the portfolio view, each row is a ranked candidate and each column is a
motif. A desired motif contributes its normalized match score. An unwanted
motif contributes one minus that score. A higher value means the sequence
better meets the requirement for that motif. The match record also gives the
normalized match score before applying the motif's role. Both values describe
agreement with a motif model. Binding probabilities require separate evidence.

Open **Search progress** in the HTML report or export it as SVG. It shows the
highest balance found by each recorded evaluation count. The steps hold the last
recorded score between those counts. When the plot samples points to fit the display, it
uses unconnected markers and gives both the displayed and recorded counts.
The search view is available for results with recorded evaluation counts.

## Verification status and display limits

A bundle checked against its own manifest is `self_consistent`. Supplying an
independently trusted `--expected-bundle-id` makes it
`externally_verified`. Execution inspection requires `--source execution`.
The inspection status is `externally_verified` with all four independently recorded
values (workspace ID, receipt checksum, wheel checksum, and source commit);
otherwise it is `readable_untrusted`.

Exact distance review stops at the declared base-comparison limit. Large
tables and figures report exact displayed and total counts rather than silently
truncating. Wide SVGs retain a readable minimum width and scroll in HTML on a
narrow screen.

## Scope of inspection

Inspection explains one result. Comparisons across runs require matching the
inputs and effort, accounting for failures, and choosing appropriate repetitions
and statistical summaries in the analysis that consumes those results.
