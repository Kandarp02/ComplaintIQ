from core.thresholds import MIN_SCORE

def decide(result):
    """Decide what happens to an analyzed complaint.
    Plain rules only: escalate to a human if ANY check fails."""
    reasons = []
    if result["urgent"]:
        reasons.append("Urgent complaint: needs a human today")
    if not result["can_answer"] or not result["draft_reply"]:
        reasons.append("Help documents do not clearly answer this complaint")
    if result["top_score"] < MIN_SCORE:
        reasons.append(f"Best match score {result['top_score']} is below {MIN_SCORE}")

    if reasons:
        return {"decision": "escalate", "reasons": reasons}
    return {"decision": "ready_for_approval", "reasons": []}