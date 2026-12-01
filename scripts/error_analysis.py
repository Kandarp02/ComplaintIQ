import pandas as pd
from core.analyze import keyword_hit

df = pd.read_csv("eval/results.csv", dtype={"id": str})
full = pd.read_csv("eval/golden_final.csv", dtype=str).set_index("id")["text"]
for c in ["exp_urgent", "exp_answerable", "pred_urgent", "pred_can_answer"]:
    df[c] = df[c].astype(str).str.lower().eq("true")
g = df[df.group == "golden"].copy()

print("A) WRONG CONFIDENT REPLY")
for _, r in pd.read_csv("eval/failures.csv", dtype={"id": str}).iterrows():
    print(f"  {r['kind']} | score {r['top_score']} | category {r['pred_category']}")
    print("  COMPLAINT:", r["text"])
    print("  DRAFT:", str(r["draft_reply"])[:300])

print("\nB) FALSE URGENT (flagged urgent, label says not urgent)")
fu = g[g.pred_urgent & ~g.exp_urgent].copy()
fu["kw"] = fu["id"].map(lambda i: keyword_hit(full.get(i, "")))
print("  total:", len(fu), "| keyword matched:", int(fu.kw.notna().sum()),
      "| LLM only:", int(fu.kw.isna().sum()))
print("  keywords involved:", fu.kw.value_counts().to_dict())

print("\nC) ANSWERABLE + NOT URGENT, BUT ESCALATED")
ae = g[g.exp_answerable & ~g.exp_urgent & (g.decision != "ready_for_approval")]
print("  total:", len(ae))
print("  scores:", sorted(ae.top_score.round(3).tolist()))
print("  score below 0.66:", int((ae.top_score < 0.66).sum()),
      "| no draft written:", int((~ae.pred_can_answer).sum()),
      "| flagged urgent:", int(ae.pred_urgent.sum()))