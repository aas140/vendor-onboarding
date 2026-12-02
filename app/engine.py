from .rules import RULES
from .models import *

def evaluate(sub: VendorSubmission) -> Decision:
    results = []
    for fn in RULES:
        try:
            results.append(fn(sub))
        except Exception as e:      # never silently approve on a crash
            results.append(RuleResult(rule_id=fn.__name__, outcome=Outcome.PENDING,
                           message=f"Rule errored ({e}); needs manual review"))

    fails = [r for r in results if r.outcome == Outcome.FAIL]
    pend  = [r for r in results if r.outcome == Outcome.PENDING]

    if fails:
        status = Status.REJECTED
        summary = "Rejected: " + "; ".join(r.message for r in fails)
    elif pend:
        status = Status.PENDING
        summary = f"{len(pend)} issue(s) need to be resolved before approval."
    else:
        status = Status.APPROVED
        summary = "All checks passed."

    actions = [r.action_needed for r in pend if r.action_needed]
    return Decision(submission_id=sub.submission_id, status=status,
                    summary=summary, results=results, actions_needed=actions)