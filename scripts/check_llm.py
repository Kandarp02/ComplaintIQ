from pydantic import BaseModel
from core.llm import ask_json

class Out(BaseModel):
    category: str
    urgent: bool

prompt = (
    "Classify this complaint into one of: credit_card, bank_account, other. "
    "Also say whether it is urgent.\n"
    "Complaint: Someone took money from my account last night and the bank "
    "will not answer my calls."
)
print(ask_json(prompt, Out))