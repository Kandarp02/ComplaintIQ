from core.retrieve import search

EDGE = [
    "my health insurance claim was denied",
    "how do I open a brokerage account to buy stocks",
    "my landlord will not return my security deposit",
    "the bank closed my account without telling me why",   # should match
    "I want to complain about the long queue in the bank branch",
]
for q in EDGE:
    source, _, score = search(q, k=1)[0]
    print(f"{score:.3f}  {q}  ->  {source[-60:]}")