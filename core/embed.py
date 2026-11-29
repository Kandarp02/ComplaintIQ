import os, time
from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
MODEL = os.environ["EMBED_MODEL"]
DIM = int(os.environ.get("EMBED_DIM", "768"))

def _embed_one(text):
    """Embed ONE text (this model merges lists into one vector, so no batching)."""
    for attempt in range(5):
        try:
            resp = client.models.embed_content(
                model=MODEL,
                contents=text,
                config={"output_dimensionality": DIM},
            )
            return resp.embeddings[0].values
        except Exception:
            if attempt == 4:
                raise
            time.sleep(2 ** attempt)            # wait 1s, 2s, 4s, 8s on errors

def embed_texts(texts, pause=0.3):
    """One vector per text. The pause keeps us inside free-tier rate limits."""
    vectors = []
    for t in texts:
        vectors.append(_embed_one(t))
        time.sleep(pause)
    return vectors

def embed_documents(chunks, titles=None):
    """For help-document chunks (used when building the index)."""
    titles = titles or ["none"] * len(chunks)
    return embed_texts([f"title: {t} | text: {c}" for t, c in zip(titles, chunks)])

def embed_query(text):
    """For a complaint at search time."""
    return _embed_one(f"task: question answering | query: {text}")