"""
--------------------------------------------------------------------------------
motif-balance
src/motif_balance/inspection/render/text.py

Show the search results and file checks in the terminal.

Module Author(s): Eric J. South
--------------------------------------------------------------------------------
"""

from __future__ import annotations

from ..model import ResultInspection


def render_text(inspection: ResultInspection) -> str:
    """Show the returned sequences, search progress, and file checks."""

    best = inspection.portfolio.candidates[0]
    best_observed = inspection.portfolio.best_observed
    selection = (
        "outside the returned set"
        if best_observed.selected_rank is None
        else f"returned at rank {best_observed.selected_rank}"
    )
    search_end = (
        "all possible sequences evaluated"
        if inspection.search.completion == "exhaustive"
        else "evaluation budget reached"
    )
    file_checks = {
        "self_consistent": "saved files agree",
        "externally_verified": "verified against supplied identifiers",
        "readable_untrusted": "files readable, origin unverified",
    }[inspection.integrity.state]
    requirements = ", ".join(
        f"{item.motif_id}: {item.direction}" for item in inspection.problem.motifs
    )
    lines = [
        (
            f"Returned {inspection.delivery.delivered_count} of "
            f"{inspection.delivery.requested_count} requested sequences."
        ),
        f"Best balance found: {best_observed.balance_score:.17g}",
        f"Best sequence found: {best_observed.sequence} ({selection})",
        "",
        f"Search stopped after {inspection.search.evaluator_calls} evaluations ({search_end}).",
        f"File checks: {file_checks}.",
        "",
        f"Design ID: {inspection.problem.problem_id}",
        f"Run ID: {inspection.run.run_id}",
        f"Result ID: {inspection.run.bundle_id}",
    ]
    if inspection.execution is not None:
        lines.extend(
            [
                f"Run folder ID: {inspection.execution.workspace_id}",
                f"Package file SHA-256: {inspection.execution.release_artifact_sha256}",
                f"Source commit: {inspection.execution.producer_revision}",
            ]
        )
    lines += [
        "",
        f"DNA length: {inspection.problem.length} bases",
        f"Motif requirements: {requirements}",
        "For seek, use the normalized best-match score. For avoid, use one minus that score.",
        "Balance is the lowest of these values. Binding requires experimental measurement.",
        "",
        f"Top returned candidate: rank {best.rank}, {best.candidate_id}",
        f"Top returned balance: {best.balance_score:.17g}",
        f"Motifs that limit balance: {', '.join(best.limiting_motif_ids)}",
        "",
        "For a figure, use --format svg --view candidate|portfolio|search.",
        "For a browser report, use --format html --out FILE.",
    ]
    return "\n".join(lines) + "\n"
