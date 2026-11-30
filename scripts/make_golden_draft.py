import os
import pandas as pd

df = pd.read_csv("data/complaints_sample.csv")

# 14 complaints per category (7 categories = 98), then 2 extras to reach 100
picked = df.groupby("category", group_keys=False).apply(
    lambda g: g.sample(14, random_state=7)
)
rest = df.drop(picked.index)
picked = pd.concat([picked, rest.sample(100 - len(picked), random_state=7)])
picked = picked.sample(frac=1, random_state=7)       # shuffle

golden = pd.DataFrame({
    "id": picked["id"],
    "text": picked["text"],
    "cfpb_category": picked["category"],   # CFPB's label, to be checked by us
    "urgency": "",                        # urgent / normal (we fill later)
    "answerable": "",                     # yes / no: do my help docs answer it?
    "expected_source": "",                # keyword of the right help page
    "reviewed": "",
})

os.makedirs("eval", exist_ok=True)
golden.to_csv("eval/golden.csv", index=False)
print(len(golden), "complaints saved to eval/golden.csv")
print(golden["cfpb_category"].value_counts())