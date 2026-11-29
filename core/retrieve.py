import numpy as np
from core.db import get_conn
from core.embed import embed_query

def search(query, k=3):
    """Return the k closest help-document chunks as (source, content, score).
    Score is cosine similarity: higher means closer in meaning (max 1.0)."""
    q = np.array(embed_query(query))
    with get_conn() as conn:
        rows = conn.execute(
            "select source, content, 1 - (embedding <=> %s) as score "
            "from help_chunks order by embedding <=> %s limit %s",
            (q, q, k),
        ).fetchall()
    return [(source, content, float(score)) for source, content, score in rows]