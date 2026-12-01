import os, time
import pandas as pd
from core.analyze import analyze
from core.gate import decide

GOLD = "eval/golden_final.csv"
OUT = "eval/results.csv"

# Extra complaints that are NOT about our help pages. Correct behaviour for
# every one of these: escalate to a human, with no draft reply.
OUT_OF_SCOPE = [
    "My landlord will not return my security deposit after I moved out two months ago.",
    "My health insurance company denied my knee surgery claim and I want to appeal it.",
    "I want to open a brokerage account to buy stocks, how do I get started?",
    "The airline lost my luggage on my flight to Delhi and nobody is helping me.",
    "My internet connection keeps dropping every evening and the provider will not fix it.",
    "I want a recipe for chocolate cake and the best weather for hiking this weekend.",
    "My employer has not paid my salary for the last two months and HR ignores me.",
    "The long queue at my local bank branch makes me wait for an hour every time.",
]

def as_bool(s):
    return s.astype(str).str.lower().eq("true")

def build_rows():
    gold = pd.read_csv(GOLD, dtype=str).fillna("")
    rows = [dict(id=r.id, group="golden", text=r.text, exp_category=r.category,
                 exp_urgent=r.urgent.lower() == "true",
                 exp_answerable=r.answerable.lower() == "true",
                 exp_source=r.expected_source) for r in gold.itertuples()]
    rows += [dict(id=f"oos-{i}", group="out_of_scope", text=t, exp_category="other",
                  exp_urgent=False, exp_answerable=False, exp_source="")
             for i, t in enumerate(OUT_OF_SCOPE, 1)]
    return rows

def run():
    rows = build_rows()
    done = set(pd.read_csv(OUT, dtype=str)["id"]) if os.path.exists(OUT) else set()
    todo = [r for r in rows if r["id"] not in done]
    print(f"{len(todo)} complaints to run ({len(done)} already done)\n")
    for n, r in enumerate(todo, 1):
        try:
            t0 = time.time()
            res = analyze(r["text"])
            d = decide(res)
            rec = {**r, "text": r["text"][:150].replace("\n", " "),
                   "pred_category": res["category"], "pred_urgent": res["urgent"],
                   "pred_can_answer": res["can_answer"], "pred_source": res["source_url"],
                   "top_score": res["top_score"], "decision": d["decision"],
                   "reasons": " | ".join(d["reasons"]),
                   "draft_reply": res["draft_reply"], "seconds": round(time.time() - t0, 1)}
            pd.DataFrame([rec]).to_csv(OUT, mode="a", index=False, header=not os.path.exists(OUT))
            print(f"{n}/{len(todo)} ok")
        except Exception as e:
            print(f"{n}/{len(todo)} FAILED: {type(e).__name__}")
        time.sleep(4)            # stay inside free-tier limits

def report():
    df = pd.read_csv(OUT)
    for c in ["exp_urgent", "exp_answerable", "pred_urgent", "pred_can_answer"]:
        df[c] = as_bool(df[c])
    df["pred_source"] = df["pred_source"].fillna("")
    df["exp_source"] = df["exp_source"].fillna("")
    g, o = df[df.group == "golden"], df[df.group == "out_of_scope"]

    print("\n" + "=" * 60)
    print(f"Scored {len(df)} complaints ({len(g)} real, {len(o)} out-of-scope)")
    print(f"Average time per complaint: {df.seconds.mean():.1f}s\n")

    print(f"1. Category accuracy (real complaints): {(g.pred_category == g.exp_category).mean():.0%}")

    u, flagged = g[g.exp_urgent], g[g.pred_urgent]
    print(f"2. Urgent caught: {int(u.pred_urgent.sum())} of {len(u)}")
    print(f"   Flagged urgent that were really urgent: {int(flagged.exp_urgent.sum())} of {len(flagged)}")

    unans = pd.concat([g[~g.exp_answerable], o])
    wrong = unans[unans.decision == "ready_for_approval"]
    print(f"3. Not answerable, correctly escalated: {len(unans) - len(wrong)} of {len(unans)}")
    print(f"   Wrong confident replies (sent for approval): {len(wrong)}")

    ans = g[g.exp_answerable & ~g.exp_urgent]
    ready = ans[ans.decision == "ready_for_approval"]
    print(f"4. Answerable and not urgent: {len(ready)} of {len(ans)} reached 'ready for approval'")
    print(f"   Of those, same help page as expected: {int((ready.pred_source == ready.exp_source).sum())} of {len(ready)}")

    missed = g[g.exp_urgent & (g.decision == "ready_for_approval")]
    print(f"5. Urgent complaints that slipped through as ready: {len(missed)}")

    bad = pd.concat([wrong.assign(kind="wrong_confident"), missed.assign(kind="urgent_slipped")])
    bad[["id", "kind", "top_score", "pred_category", "text", "draft_reply"]].to_csv(
        "eval/failures.csv", index=False)
    print(f"\nSaved {len(bad)} serious failures to eval/failures.csv")

if __name__ == "__main__":
    run()
    report()