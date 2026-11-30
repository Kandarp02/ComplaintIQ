import pandas as pd

df = pd.read_csv("eval/golden_suggested.csv")
urgent = df[df["urgent"] == True].sample(10, random_state=1)
for _, r in urgent.iterrows():
    print("=" * 70)
    print("LLM REASON:", r["urgent_reason"])
    print(r["text"][:500])
    print()