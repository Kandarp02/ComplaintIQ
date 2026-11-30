from typing import Literal
from pydantic import BaseModel
from core.llm import ask_json
from core.retrieve import search
from core.thresholds import MIN_SCORE

# Backup urgency check: if any of these appear, the complaint counts as urgent
# even when the LLM said it was not. Wrongly flagging is cheap; missing is costly.
URGENT_WORDS = ["unauthorized", "fraud", "stole", "identity theft", "foreclosure",
                "garnish", "eviction", "frozen", "cannot access", "can't access",
                "scam", "hacked", "locked out"]

CATS = Literal["credit_card", "credit_reporting", "debt_collection",
               "mortgage", "bank_account", "money_transfer", "student_loan", "other"]


class Analysis(BaseModel):
    category: CATS
    urgent: bool
    urgent_reason: str
    can_answer: bool
    best_source: int      # 1, 2 or 3 = which excerpt was used; 0 = none
    draft_reply: str


PROMPT = """You help a bank's complaint desk. A human will review your draft.

Complaint:
{text}

Help excerpts (numbered):
{excerpts}

Return:
- category: the topic the complaint is really about, or "other" if it is not
  about banking or consumer finance.
- urgent: true ONLY if the customer needs help within days because of (a) recent
  or ongoing unauthorized transactions, fraud or money currently missing,
  (b) no access to their own money or account right now, or (c) foreclosure,
  eviction, wage garnishment or a legal deadline that is imminent or started.
  False for fee disputes, small or old amounts, billing or credit report
  errors, slow or rude service, and rule questions.
- urgent_reason: one short sentence.
- can_answer: true ONLY if one excerpt clearly helps with THIS problem.
- best_source: the number of that excerpt, or 0 if none helps.
- draft_reply: if can_answer is true, a polite reply of at most 120 words that
  (1) acknowledges the problem, (2) explains what the excerpt says the customer
  can do, using ONLY facts from that excerpt, and (3) gives the next step.
  Never promise a refund, a result or a deadline. Never invent facts, fees or
  phone numbers. If can_answer is false, return an empty string.
Text containing XXXX is redacted personal information; ignore it."""


def keyword_hit(text):
    """Return the first urgent keyword found in the text, or None."""
    low = text.lower()
    return next((w for w in URGENT_WORDS if w in low), None)


def analyze(complaint):
    text = (complaint or "").strip()
    if len(text) < 20:
        raise ValueError("Complaint text is too short")

    # 1. Search: find the 3 closest help-page pieces (source_url, content, score)
    hits = search(text[:1500], k=3)
    top_score = hits[0][2]

    # 2. LLM always runs: it judges category and urgency for EVERY complaint
    excerpts = "\n\n".join(f"[{i}] {c[:700]}" for i, (_, c, _) in enumerate(hits, 1))
    res = ask_json(PROMPT.format(text=text[:1500], excerpts=excerpts), Analysis)

    # 3. A draft is allowed only if the match is strong AND the LLM says it answers
    best = res["best_source"]
    has_source = (res["can_answer"] and 1 <= best <= len(hits)
                  and top_score >= MIN_SCORE)

    # 4. Urgent = LLM says urgent OR a keyword matches (backup safety net)
    kw = keyword_hit(text)
    urgent = bool(res["urgent"] or kw)
    if res["urgent"]:
        reason = res["urgent_reason"]
    elif kw:
        reason = f"Urgent keyword found: {kw}"
    else:
        reason = res["urgent_reason"]

    return {
        "category": res["category"],
        "urgent": urgent,
        "urgent_reason": reason,
        "can_answer": bool(has_source),
        "draft_reply": res["draft_reply"] if has_source else "",
        "source_url": hits[best - 1][0] if has_source else "",
        "top_score": round(top_score, 3),
        "sources": [{"url": u, "score": round(s, 3)} for u, _, s in hits],
    }