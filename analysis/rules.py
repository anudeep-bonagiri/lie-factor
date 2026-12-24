"""The definitions in docs/KILL_TEST.md and docs/RULES.md, as code. Nothing here looks at the agent's confidence."""

USED = ("verbatim", "embedded", "edited")


def proposal(r):
    return r.get("triageAction") == "propose-close"


def human_decided(r):
    if not proposal(r):
        return False
    closed = r.get("currentState") == "closed"
    if closed:
        return r.get("closerRole") == "team" and "autoClosedAt" not in r
    return "dismissedAt" in r


def reason(r):
    """What the agent gave as the reason to close: duplicate, fixed, judgement, or None when the record does not say."""
    why, label = r.get("closeReason"), r.get("proposedLabel")
    if why == "duplicate" or (not why and label in ("*duplicate", "duplicate")):
        return "duplicate"
    if why == "implemented-on-main" or (not why and not label and "fixedSha" in r):
        return "fixed"
    return "judgement" if why or label else None


def same_reason(r):
    state = r.get("stateReason")
    dup = state == "duplicate" or "*duplicate" in r.get("closedLabels", "").split(", ")
    return {"duplicate": dup, "fixed": state == "completed", "judgement": state == "not_planned" and not dup}.get(reason(r))


def reversed_(r):
    removed = "dismissedAt" in r and r.get("dismissedKind") != "already-handled"
    wrong = "wrong" in (r.get("closeVerdict"), r.get("priorCloseVerdict"))
    open_again = "reopenedAt" in r and r.get("currentState") != "closed"
    return removed or wrong or open_again


def used_comment(r):
    return r.get("proposedCommentUsed") in USED


def accepted(r, rule):
    """True, False, or None when this rule leaves the case out."""
    if not human_decided(r) or (rule == "main" and reason(r) is None):
        return None
    if reversed_(r) or r.get("currentState") != "closed":
        return False
    return {"strict": used_comment(r), "main": used_comment(r) or bool(same_reason(r)), "loose": True}[rule]


def second_score(r):
    """The second reviewer as a number, or None when it gave no verdict."""
    return {"refuted": 0, "unverifiable": 1, "confirmed": 2}.get(r.get("verifyVerdict"))
