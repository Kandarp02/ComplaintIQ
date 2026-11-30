import os, time, json
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
MODEL = os.environ["LLM_MODEL"]

def ask_json(prompt, schema):
    """Ask the LLM and get back a Python dict that matches `schema`
    (a pydantic class). Retries a few times if we hit a rate limit."""
    for attempt in range(5):
        try:
            resp = client.models.generate_content(
                model=MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=schema,
                    temperature=0.2,          # low = more consistent answers
                ),
            )
            return json.loads(resp.text)
        except Exception:
            if attempt == 4:
                raise
            time.sleep(2 ** attempt)          # wait 1s, 2s, 4s, 8s