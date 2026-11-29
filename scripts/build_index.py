import glob, os
import numpy as np
from core.chunking import chunk_text
from core.embed import embed_documents
from core.db import get_conn

def main():
    rows = []   # (source_url, title, chunk_index, chunk_text)
    for path in sorted(glob.glob("data/help_docs/*.txt")):
        with open(path, encoding="utf-8") as f:
            url, _, body = f.read().partition("\n")      # line 1 = URL, rest = text
        title = os.path.splitext(os.path.basename(path))[0].replace("_", " ").replace("-", " ")
        for i, chunk in enumerate(chunk_text(body)):
            rows.append((url.strip(), title, i, chunk))

    print(f"{len(rows)} chunks from documents. Embedding (this takes a few minutes)...")
    # Embed everything FIRST, so a failure never leaves the table half-empty.
    vectors = embed_documents([r[3] for r in rows], [r[1] for r in rows])

    with get_conn() as conn:
        conn.execute("truncate help_chunks restart identity")   # safe to re-run
        for (url, title, i, chunk), vec in zip(rows, vectors):
            conn.execute(
                "insert into help_chunks (source, chunk_index, content, embedding) "
                "values (%s, %s, %s, %s)",
                (url, i, chunk, np.array(vec)),
            )
    print("done")

if __name__ == "__main__":
    main()