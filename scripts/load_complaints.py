"""Load, filter, map, and sample a public CFPB complaints dataset."""
"""Load, filter, map, and sample a public CFPB complaints dataset.

Strategy:
1. Stream hpe-ai/customer-complaints (30 k rows) to fill most category buckets.
2. Supplement any under-filled categories (esp. money_transfer, mortgage)
   from Mouwiya/cfpb-consumer-complaints.
3. Take a balanced random sample of up to 500 rows (seed 42, max 90 / category).
"""

import json
from pathlib import Path
import random

from datasets import load_dataset
import httpx2
import huggingface_hub
import pandas as pd

# Force IPv4 for Hugging Face Hub downloads on Windows where IPv6 getaddrinfo can fail.
# Fix: the `datasets` library uses httpx2 internally and fails on Windows if the
# OS resolves to IPv6 for huggingface.co.  Force IPv4.
huggingface_hub.set_client_factory(
    lambda: httpx2.Client(
        transport=httpx2.HTTPTransport(local_address="0.0.0.0"),
        follow_redirects=True,
    )
)

DATASET_CANDIDATES = (
    "hpe-ai/customer-complaints",
    "Mouwiya/cfpb-consumer-complaints",
    "consumer-finance-complaints",
)
from datasets import load_dataset  # noqa: E402  (must come after the factory is set)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

PRIMARY_DATASET = "hpe-ai/customer-complaints"
FALLBACK_DATASET = "Mouwiya/cfpb-consumer-complaints"

CATEGORIES = (
    "credit_card",
    "credit_reporting",
    "debt_collection",
    "mortgage",
    "bank_account",
    "money_transfer",
    "student_loan",
)

# Maps raw CFPB Product strings into our 7 standardized ComplaintIQ categories.
PRODUCT_TO_CATEGORY = {
# Maps raw CFPB Product strings → our 7 categories.
# Both datasets use different Product strings for the same concepts.
PRODUCT_TO_CATEGORY: dict[str, str] = {
    # credit_card
    "Credit card": "credit_card",
    "Credit card or prepaid card": "credit_card",
    "Prepaid card": "credit_card",
    # credit_reporting
    "Credit reporting": "credit_reporting",
    "Credit reporting, credit repair services, or other personal consumer reports": "credit_reporting",
    "Credit reporting or other personal consumer reports": "credit_reporting",
    # debt_collection
    "Debt collection": "debt_collection",
    # mortgage
    "Mortgage": "mortgage",
    # bank_account
    "Bank account or service": "bank_account",
    "Checking or savings account": "bank_account",
    "Bank account or service": "bank_account",
    # money_transfer
    "Money transfer, virtual currency, or money service": "money_transfer",
    "Money transfers": "money_transfer",
    # student_loan
    "Student loan": "student_loan",
}

MIN_LEN = 200
MAX_LEN = 2000
MAX_TOTAL = 500
MAX_PER_CATEGORY = 90
SEED = 42

CATEGORY_MAP_PATH = Path("data/category_map.json")
OUTPUT_CSV_PATH = Path("data/complaints_sample.csv")


def _find_column(columns: list[str], candidates: tuple[str, ...]) -> str | None:
    """Find the first matching column name (case-insensitive)."""
    lower_map = {col.lower(): col for col in columns}
    for name in candidates:
        if name.lower() in lower_map:
            return lower_map[name.lower()]
# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _narrative_col(first_row: dict) -> str | None:
    """Find the complaint narrative column in a row dict."""
    for name in ("Consumer_complaint_narrative", "consumer_complaint_narrative",
                 "narrative", "text"):
        if name in first_row:
            return name
    return None


def _collect_rows_from_dataset(name: str) -> list[dict]:
    """Load/stream a Hugging Face dataset, print schema, and collect valid mapped rows."""
    print(f"Trying dataset: {name}")
    # Stream first so large datasets don't require downloading gigabytes up front.
    ds = load_dataset(name, split="train", streaming=True)
    iterator = iter(ds)
    sample_rows = []
    for _ in range(3):
        try:
            sample_rows.append(next(iterator))
        except StopIteration:
            break
def _product_col(first_row: dict) -> str | None:
    for name in ("Product", "product"):
        if name in first_row:
            return name
    return None

    if not sample_rows:
        raise ValueError(f"Dataset {name} is empty.")

    cols = list(sample_rows[0].keys())
    print("Columns:", cols)
    for idx, sample in enumerate(sample_rows):
        print(f"Sample row {idx}:", sample)
def _id_col(first_row: dict) -> str | None:
    for name in ("Complaint_ID", "complaint_id", "id"):
        if name in first_row:
            return name
    return None

    text_col = _find_column(
        cols,
        ("Consumer_complaint_narrative", "consumer_complaint_narrative", "narrative", "text"),
    )
    product_col = _find_column(cols, ("Product", "product"))
    if not text_col or not product_col:
        raise ValueError(f"Dataset {name} lacks narrative or product column.")

    id_col = _find_column(cols, ("Complaint_ID", "complaint_id", "id"))
    issue_col = _find_column(cols, ("Issue", "issue"))
def _issue_col(first_row: dict) -> str | None:
    for name in ("Issue", "issue"):
        if name in first_row:
            return name
    return None

    # Shuffle stream deterministically and collect up to MAX_PER_CATEGORY per category.
    shuffled = load_dataset(name, split="train", streaming=True).shuffle(
        seed=SEED, buffer_size=10_000
    )
    buckets: dict[str, list[dict]] = {cat: [] for cat in CATEGORIES}

    for idx, row in enumerate(shuffled):
        if idx >= 250_000:
def _stream_into_buckets(
    dataset_name: str,
    buckets: dict[str, list[dict]],
    row_limit: int = 200_000,
) -> None:
    """Stream a Hugging Face dataset and fill missing bucket slots.

    Stops early when every category already has MAX_PER_CATEGORY entries or
    after `row_limit` rows, whichever comes first.
    """
    print(f"  Streaming: {dataset_name}")
    ds = load_dataset(dataset_name, split="train", streaming=True)
    first_row = next(iter(ds))
    n_col = _narrative_col(first_row)
    p_col = _product_col(first_row)
    if not n_col or not p_col:
        print(f"  Skipping {dataset_name}: missing narrative/product column.")
        return

    id_c = _id_col(first_row)
    iss_c = _issue_col(first_row)
    print(f"  Columns: {list(first_row.keys())}")

    # Print 3 sample rows so the reader can see the real schema.
    it = iter(ds)
    for idx in range(3):
        row = next(it)
        print(f"  Sample row {idx}:", {k: str(v)[:100] for k, v in row.items()})

    # Main streaming pass.
    for idx, row in enumerate(ds):
        if idx >= row_limit:
            break
        if all(len(buckets[cat]) >= MAX_PER_CATEGORY for cat in CATEGORIES):
        if all(len(buckets[c]) >= MAX_PER_CATEGORY for c in CATEGORIES):
            break

        raw_text = row.get(text_col)
        if not raw_text:
        raw = row.get(n_col)
        if not raw:
            continue
        text = str(raw_text).strip()
        text = str(raw).strip()
        if not (MIN_LEN <= len(text) <= MAX_LEN):
            continue

        product = str(row.get(product_col) or "").strip()
        product = str(row.get(p_col) or "").strip()
        category = PRODUCT_TO_CATEGORY.get(product)
        if not category or len(buckets[category]) >= MAX_PER_CATEGORY:
        if not category:
            continue
        if len(buckets[category]) >= MAX_PER_CATEGORY:
            continue

        complaint_id = (
            str(row.get(id_col)) if id_col and row.get(id_col) is not None else str(idx)
            str(row[id_c]) if id_c and row.get(id_c) is not None else str(idx)
        )
        issue = str(row.get(issue_col) or "").strip() if issue_col else ""
        issue = str(row[iss_c]).strip() if iss_c and row.get(iss_c) else ""
        buckets[category].append(
            {
                "id": complaint_id,
                "text": text,
                "product": product,
                "category": category,
                "issue": issue,
            }
            {"id": complaint_id, "text": text, "product": product,
             "category": category, "issue": issue}
        )

    missing_cats = [cat for cat, items in buckets.items() if not items]
    if missing_cats:
        raise ValueError(f"Dataset {name} is missing categories: {missing_cats}")

    collected: list[dict] = []
def _balanced_sample(buckets: dict[str, list[dict]]) -> pd.DataFrame:
    """Round-robin over categories to produce a sample of up to 500 rows."""
    import random
    rng = random.Random(SEED)
    for cat in CATEGORIES:
        collected.extend(buckets[cat])
    return collected
        rng.shuffle(buckets[cat])

    total_limit = 500
    selected: list[dict] = []
    pointers = {c: 0 for c in CATEGORIES}

def _load_first_available_dataset() -> pd.DataFrame:
    """Try each Hugging Face dataset candidate until one has all 7 categories."""
    for name in DATASET_CANDIDATES:
        try:
            rows = _collect_rows_from_dataset(name)
            return pd.DataFrame(rows, columns=["id", "text", "product", "category", "issue"])
        except Exception as exc:
            print(f"Skipping {name}: {exc}")
    while len(selected) < total_limit:
        added = False
        for cat in CATEGORIES:
            if len(selected) >= total_limit:
                break
            ptr = pointers[cat]
            if ptr < len(buckets[cat]):
                selected.append(buckets[cat][ptr])
                pointers[cat] += 1
                added = True
        if not added:
            break

    raise RuntimeError("Could not load any CFPB complaints dataset with all 7 categories.")
    return pd.DataFrame(selected, columns=["id", "text", "product", "category", "issue"])


def _balanced_sample(df: pd.DataFrame) -> pd.DataFrame:
    """Sample up to MAX_TOTAL rows evenly across categories, capped at MAX_PER_CATEGORY."""
    rng = random.Random(SEED)
    buckets: dict[str, list[dict]] = {}
# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

    for category in CATEGORIES:
        cat_rows = df[df["category"] == category].to_dict(orient="records")
        rng.shuffle(cat_rows)
        buckets[category] = cat_rows[:MAX_PER_CATEGORY]

    selected: list[dict] = []
    indices = {category: 0 for category in CATEGORIES}
def main() -> None:
    """Download complaints, build balanced sample, and save to CSV."""

    # Round-robin across categories so every category gets a fair share up to MAX_TOTAL.
    while len(selected) < MAX_TOTAL:
        added_any = False
        for category in CATEGORIES:
            if len(selected) >= MAX_TOTAL:
                break
            idx = indices[category]
            if idx < len(buckets[category]):
                selected.append(buckets[category][idx])
                indices[category] += 1
                added_any = True
        if not added_any:
            break
    # One bucket per category — we fill them from two datasets.
    buckets: dict[str, list[dict]] = {cat: [] for cat in CATEGORIES}

    return pd.DataFrame(selected, columns=["id", "text", "product", "category", "issue"])
    # Pass 1: primary dataset (hpe-ai — large, covers most categories)
    print(f"\nPass 1 — {PRIMARY_DATASET}")
    _stream_into_buckets(PRIMARY_DATASET, buckets)

    # Print bucket sizes after pass 1 so we can see what is missing.
    print("\nBucket sizes after pass 1:")
    for cat in CATEGORIES:
        print(f"  {cat}: {len(buckets[cat])}")

def main() -> None:
    """Load dataset, filter narratives, map categories, and save balanced sample."""
    filtered_df = _load_first_available_dataset()
    # Pass 2: supplement any empty/under-filled categories from Mouwiya.
    missing = [c for c in CATEGORIES if len(buckets[c]) < MAX_PER_CATEGORY]
    if missing:
        print(f"\nPass 2 — {FALLBACK_DATASET} (filling: {missing})")
        _stream_into_buckets(FALLBACK_DATASET, buckets)

    # Save the product -> category mapping used for this dataset.
    print("\nBucket sizes after pass 2:")
    for cat in CATEGORIES:
        print(f"  {cat}: {len(buckets[cat])}")

    empty = [c for c in CATEGORIES if not buckets[c]]
    if empty:
        raise RuntimeError(f"No rows collected for categories: {empty}")

    # Save the product→category mapping as JSON.
    CATEGORY_MAP_PATH.parent.mkdir(parents=True, exist_ok=True)
    CATEGORY_MAP_PATH.write_text(
        json.dumps(PRODUCT_TO_CATEGORY, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    sample_df = _balanced_sample(filtered_df)
    sample_df = _balanced_sample(buckets)

    OUTPUT_CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    sample_df.to_csv(OUTPUT_CSV_PATH, index=False, encoding="utf-8")

    print(f"\nSaved {len(sample_df)} rows to {OUTPUT_CSV_PATH}")
    print("Category counts:")
    print(sample_df["category"].value_counts().sort_index().to_string())


if __name__ == "__main__":
    main()
