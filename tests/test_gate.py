from core.gate import decide

def good():
    return {"urgent": False, "can_answer": True,
            "draft_reply": "text", "top_score": 0.70}

def test_good_complaint_goes_to_approval():
    assert decide(good())["decision"] == "ready_for_approval"

def test_urgent_always_escalates():
    r = good(); r["urgent"] = True
    assert decide(r)["decision"] == "escalate"

def test_cannot_answer_escalates():
    r = good(); r["can_answer"] = False
    assert decide(r)["decision"] == "escalate"

def test_empty_reply_escalates():
    r = good(); r["draft_reply"] = ""
    assert decide(r)["decision"] == "escalate"

def test_low_score_escalates():
    r = good(); r["top_score"] = 0.60
    assert decide(r)["decision"] == "escalate"

def test_multiple_reasons_are_all_listed():
    r = good(); r["urgent"] = True; r["top_score"] = 0.50
    assert len(decide(r)["reasons"]) == 2