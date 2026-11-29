import pandas as pd

df = pd.read_csv("data/complaints_sample.csv")
for cat in df["category"].unique()[:5]:          # one complaint from 5 categories
    row = df[df["category"] == cat].iloc[0]
    print("=" * 70)
    print("CATEGORY:", row["category"], "| PRODUCT:", row["product"], "| ISSUE:", row["issue"])
    print(row["text"][:700])
    print()