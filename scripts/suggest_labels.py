import os, time
import pandas as pd
from typing import Literal
from pydantic import BaseModel
from core.llm import ask_json
from core.retrieve import search

CATS = Literal["credit_card", "credit_reporting", "debt_collection",
               "mortgage", "bank_account", "money_transfer", "student_loan"]

class Label(BaseModel):
    category: CATS
    urgent: bool
    urgent_reason: str
    answerable: bool
    best_source: int        # 1, 2 or 3 = which help excerpt answers it; 0 = none

PROMPT = """You label customer complaints sent to a financial company.

Complaint:
{text}

Help excerpts (numbered):
{excerpts}

Return:
- category: the topic the complaint is really about.
- urgent: true ONLY if the complaint involves unauthorized transactions or fraud,
  money already lost or stolen, an account frozen so the person cannot access
  their money, foreclosure/eviction/legal deadlines, or threats. Otherwise false.
- urgent_reason: one short sentence.
- answerable: true ONLY if one excerpt clearly helps the customer with THIS problem.
- best_source: the number of that excerpt, or 0 if none helps.
Text containing XXXX is redacted personal information; ignore it."""

df = pd.read_csv("eval/golden.csv", dtype=str).fillna("")
out_path = "eval/golden_suggested.csv"
done = set(pd.read_csv(out_path, dtype=str)["id"]) if os.path.exists(out_path) else set()

for n, row in enumerate(df.itertuples(), 1):
    if row.id in done:
        continue
    try:
        hits = search(row.text[:1500], k=3)
        excerpts = "\n\n".join(f"[{i}] {c[:600]}" for i, (_, c, _) in enumerate(hits, 1))
        res = ask_json(PROMPT.format(text=row.text[:1500], excerpts=excerpts), Label)
        best = res["best_source"]
        rec = {
            "id": row.id, "text": row.text, "cfpb_category": row.cfpb_category,
            "llm_category": res["category"], "urgent": res["urgent"],
            "urgent_reason": res["urgent_reason"], "answerable": res["answerable"],
            "best_source_url": hits[best - 1][0] if 1 <= best <= len(hits) else "",
            "top_score": round(hits[0][2], 3),
            "my_category": "", "my_urgent": "", "my_answerable": "",
        }
        pd.DataFrame([rec]).to_csv(out_path, mode="a", index=False,
                                   header=not os.path.exists(out_path))
        print(f"{n}/100 ok")
    except Exception as e:
        print(f"{n}/100 FAILED: {type(e).__name__}")
    time.sleep(4)        # stay inside free-tier rate limits

out = pd.read_csv(out_path)
print("\nrows:", len(out))
print("LLM category matches CFPB label:", round((out.llm_category == out.cfpb_category).mean(), 2))
print("urgent:", int(out.urgent.sum()), "| answerable:", int(out.answerable.sum()))