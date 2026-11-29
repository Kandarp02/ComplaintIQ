"""Tests verifying the sampled CFPB complaints dataset."""

from pathlib import Path

import pandas as pd

SAMPLE_CSV_PATH = Path("data/complaints_sample.csv")
CATEGORY_MAP_PATH = Path("data/category_map.json")

EXPECTED_CATEGORIES = {
    "credit_card",
    "credit_reporting",
    "debt_collection",
    "mortgage",
    "bank_account",
    "money_transfer",
    "student_loan",
}


def test_complaints_sample_valid():
    """Verify sample CSV exists, has no empty text, valid lengths, and balanced categories."""
    assert CATEGORY_MAP_PATH.exists(), f"Missing mapping file: {CATEGORY_MAP_PATH}"
    assert SAMPLE_CSV_PATH.exists(), f"Missing sample CSV: {SAMPLE_CSV_PATH}"

    df = pd.read_csv(SAMPLE_CSV_PATH)
    assert list(df.columns) == ["id", "text", "product", "category", "issue"]
    assert 0 < len(df) <= 500

    # No empty text and every narrative within 200-2000 characters.
    assert df["text"].notna().all(), "Found NaN complaint text"
    texts = df["text"].astype(str).str.strip()
    assert (texts.str.len() > 0).all(), "Found empty complaint text"
    assert (texts.str.len() >= 200).all(), "Found text shorter than 200 characters"
    assert (texts.str.len() <= 2000).all(), "Found text longer than 2000 characters"

    # Every expected category must be present and none above 90 rows.
    counts = df["category"].value_counts().to_dict()
    assert set(counts.keys()) == EXPECTED_CATEGORIES, (
        f"Expected categories {EXPECTED_CATEGORIES}, got {set(counts.keys())}"
    )
    for category, count in counts.items():
        assert count <= 90, f"Category '{category}' has {count} rows (max 90)"
