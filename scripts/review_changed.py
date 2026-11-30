import pandas as pd

df = pd.read_csv("eval/golden_suggested.csv")
changed = df[(df["urgent"] == True) & (df["urgent_v2"] == False)]
print("changed from urgent to not urgent:", len(changed), "\n")
for _, r in changed.sample(8, random_state=3).iterrows():
    print("=" * 70)
    print("NEW REASON:", r["urgent_v2_reason"])
    print(r["text"][:450])
    print()