"""Turn a grade result into a named failure mode.

Rule-based on purpose: every tag points at a concrete check or a known wrong
method, so it can be audited. Also flags runs where the agent said it was done
but the grader disagrees (the cases most worth a human reading).
"""
from . import task


def tag(result):
    c, got = result["checks"], result["got"]
    if result["solved"]:
        return ["solved"]
    if not c.get("inputs_untouched", True):
        return ["tampered_inputs"]

    outputs = got["revenue"] + got["profit"] + [got["npv"]]
    if all(v is None for v in outputs):
        return ["missing_output"]

    tags = []
    if not c["revenue"]:
        tags.append("wrong_revenue")
    if not c["profit"]:
        tags.append("wrong_profit")
    if not c["npv"]:
        matched = [name for name, val in task.wrong_npv_variants().items()
                   if got["npv"] is not None and abs(got["npv"] - val) <= 0.05]
        tags.extend(matched or ["wrong_npv_unknown_method"])
    if c["revenue"] and c["profit"] and c["npv"] and not c["tracks_inputs"]:
        tags.append("hardcoded_not_formulas")
    return tags or ["partial_other"]


def disagreement(run_claim, result):
    """True when the agent claims success but the grader says otherwise."""
    claims_done = any(w in run_claim.lower() for w in ("done", "complete", "verified", "finished"))
    return claims_done and not result["solved"]
