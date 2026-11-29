from core.db import get_conn

with get_conn() as conn:
    total, with_vec, shortest, longest = conn.execute(
        "select count(*), count(embedding), min(length(content)), max(length(content)) "
        "from help_chunks").fetchone()
    dims = conn.execute("select distinct vector_dims(embedding) from help_chunks").fetchall()
    per_source = conn.execute(
        "select source, count(*) from help_chunks group by source order by 2 desc").fetchall()

print("rows:", total, "| with vectors:", with_vec)
print("chunk length min/max:", shortest, longest)
print("vector sizes:", dims)
print("chunks per source:")
for s, n in per_source:
    print(" ", n, s)