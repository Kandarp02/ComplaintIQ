import pandas as pd

df = pd.read_csv("eval/golden_suggested.csv")

# Keep only complaints where CFPB and the LLM agree on the category.
final = df[df["llm_category"] == df["cfpb_category"]].copy()

golden = pd.DataFrame({
    "id": final["id"],
    "text": final["text"],
    "category": final["cfpb_category"],
    "urgent": final["urgent_v2"],            # the tighter urgency rule
    "answerable": final["answerable"],
    "expected_source": final["best_source_url"],
})
golden.to_csv("eval/golden_final.csv", index=False)

print("final test set:", len(golden), "complaints")
print(golden["category"].value_counts())
print("urgent:", int(golden["urgent"].sum()),
      "| answerable:", int(golden["answerable"].sum()))