import numpy as np
from core.embed import embed_texts

def cos(a, b):
    a, b = np.array(a), np.array(b)
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))

texts = [
    "I was charged twice on my card",       # 0
    "duplicate charge on my credit card",   # 1 (similar to 0)
    "recipe for making pasta",              # 2 (unrelated)
]
v = embed_texts(texts)

print("vectors returned:", len(v), "(expect 3)")
print("vector length   :", len(v[0]), "(expect 768)")
print("empty input     :", embed_texts([]))
print("similar         :", round(cos(v[0], v[1]), 3))
print("unrelated       :", round(cos(v[0], v[2]), 3))