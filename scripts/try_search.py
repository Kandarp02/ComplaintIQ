from core.retrieve import search

RELEVANT = [
    "I was charged twice for the same purchase on my credit card and the merchant refuses to refund me",
    "There are transactions on my checking account that I never made",
    "My bank charged me three overdraft fees in one day even though my paycheck had been deposited",
    "A debt collector keeps calling me about a debt that is not mine",
    "There is an account on my credit report that I do not recognize",
    "My mortgage servicer misapplied my payment and now says I am late",
    "I sent a wire transfer to the wrong person and my bank will not help me get it back",
    "My student loan servicer will not tell me why my balance went up",
]
IRRELEVANT = [
    "best pizza places in Pune",
    "how to learn guitar quickly",
    "what is the weather tomorrow",
]

def top(q):
    return search(q, k=1)[0]

print(f"{'SCORE':>6}  QUERY  ->  TOP SOURCE")
rel_scores, irr_scores = [], []
for label, queries, bucket in (("RELEVANT", RELEVANT, rel_scores),
                               ("IRRELEVANT", IRRELEVANT, irr_scores)):
    print(f"\n{label}")
    for q in queries:
        source, content, score = top(q)
        bucket.append(score)
        print(f"{score:6.3f}  {q[:60]}  ->  {source}")

print(f"\nlowest relevant top score : {min(rel_scores):.3f}")
print(f"highest irrelevant top score: {max(irr_scores):.3f}")