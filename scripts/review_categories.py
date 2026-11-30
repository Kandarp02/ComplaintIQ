import pandas as pd

CATS = ["credit_card", "credit_reporting", "debt_collection", "mortgage",
        "bank_account", "money_transfer", "student_loan"]
path = "eval/golden_suggested.csv"
df = pd.read_csv(path, dtype={"my_category": str})
df["my_category"] = df["my_category"].fillna("")

# Where both agree, accept that label. Where they differ, ask you.
agree = df["llm_category"] == df["cfpb_category"]
df.loc[agree & (df["my_category"] == ""), "my_category"] = df["llm_category"]
todo = df[(df["my_category"] == "")].index
print(f"{len(todo)} complaints to decide. Press Ctrl+C any time; progress is saved.\n")

for i in todo:
    r = df.loc[i]
    print("=" * 70)
    print(r["text"][:600])
    print(f"\n  c = CFPB says: {r['cfpb_category']}")
    print(f"  l = LLM says : {r['llm_category']}")
    print("  or type a number: " + ", ".join(f"{k}={c}" for k, c in enumerate(CATS, 1)))
    ans = input("Your choice (c / l / number): ").strip().lower()
    if ans == "c":
        df.loc[i, "my_category"] = r["cfpb_category"]
    elif ans == "l":
        df.loc[i, "my_category"] = r["llm_category"]
    elif ans.isdigit() and 1 <= int(ans) <= len(CATS):
        df.loc[i, "my_category"] = CATS[int(ans) - 1]
    else:
        print("skipped"); continue
    df.to_csv(path, index=False)

print("\nremaining undecided:", int((df["my_category"] == "").sum()))