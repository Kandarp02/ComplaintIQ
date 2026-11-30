import json
from core.analyze import analyze

TESTS = {
    "overdraft (should answer, not urgent)":
        "My bank charged me three overdraft fees in one day even though my "
        "paycheck had been deposited that morning. I want to understand why.",
    "fraud (should be urgent)":
        "Someone took $1,800 from my checking account last night with card "
        "transactions I never made. My card is still in my wallet and the bank "
        "is not answering.",
    "out of scope (should NOT answer)":
        "My landlord will not return my security deposit after I moved out "
        "two months ago and he stopped replying to my messages.",
}
for name, text in TESTS.items():
    print("=" * 70, "\n", name)
    print(json.dumps(analyze(text), indent=2)[:1500])