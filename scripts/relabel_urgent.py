import time
import pandas as pd
from pydantic import BaseModel
from core.llm import ask_json

class U(BaseModel):
    urgent: bool
    reason: str

PROMPT = """You triage complaints for a financial company.

Complaint:
{text}

Mark urgent = true ONLY if the customer needs help within days because:
(a) unauthorized transactions or fraud that are recent or still ongoing, or
    money is currently missing; or
(b) the customer cannot access their own money or account right now; or
(c) foreclosure, eviction, wage garnishment or a legal deadline is imminent
    or has already started.
Mark urgent = false for: fee disputes, small or old amounts, billing or credit
report errors, slow or rude customer service, questions about rules, and
problems that already happened and are mostly resolved.
Text with XXXX is redacted personal information; ignore it.
Give one short sentence as the reason."""

df = pd.read_csv("eval/golden_suggested.csv")
flags, reasons = [], []
for n, text in enumerate(df["text"], 1):
    try:
        r = ask_json(PROMPT.format(text=text[:1500]), U)
        flags.append(r["urgent"]); reasons.append(r["reason"])
        print(f"{n}/100 ok")
    except Exception as e:
        flags.append(None); reasons.append("FAILED")
        print(n, "FAILED", type(e).__name__)
    time.sleep(4)                      # stay inside free-tier limits

df["urgent_v2"] = flags
df["urgent_v2_reason"] = reasons
df.to_csv("eval/golden_suggested.csv", index=False)
print("old rule urgent:", int((df["urgent"] == True).sum()),
      "| new rule urgent:", int((df["urgent_v2"] == True).sum()))