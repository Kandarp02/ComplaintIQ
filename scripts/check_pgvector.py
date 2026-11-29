import numpy as np
from core.db import get_conn
from core.embed import embed_texts, embed_query

docs = [
    "How to dispute a duplicate charge on your credit card",
    "How to fix errors on your credit report",
    "Recipe for making pasta at home",
]
vecs = embed_texts(docs)

with get_conn() as conn:
    for i, (d, v) in enumerate(zip(docs, vecs)):
        conn.execute(
            "insert into help_chunks (source, chunk_index, content, embedding) "
            "values (%s, %s, %s, %s)",
            ("TEST", i, d, np.array(v)),
        )
    q = np.array(embed_query("I was charged twice for the same purchase"))
    rows = conn.execute(
        "select content, 1 - (embedding <=> %s) as score "
        "from help_chunks where source = 'TEST' "
        "order by embedding <=> %s limit 3",
        (q, q),
    ).fetchall()
    for content, score in rows:
        print(round(score, 3), content)
    conn.execute("delete from help_chunks where source = 'TEST'")   # clean up