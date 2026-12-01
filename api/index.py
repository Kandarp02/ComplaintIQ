from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from core.analyze import analyze
from core.gate import decide
from pathlib import Path
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="ComplaintIQ")


class ComplaintIn(BaseModel):
    # Limits protect your free API quota from huge or empty inputs.
    text: str = Field(min_length=20, max_length=3000)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/process")
def process(body: ComplaintIn):
    try:
        result = analyze(body.text)
    except ValueError as e:                       # bad input
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        # Log only the error type (never keys or full details), tell the user a safe message.
        print("analyze failed:", type(e).__name__, str(e)[:300])
        raise HTTPException(status_code=502, detail="Analysis failed. Please try again.")
    return {**result, **decide(result)}



PUBLIC = Path(__file__).resolve().parent.parent / "public"
if PUBLIC.is_dir():
    app.mount("/", StaticFiles(directory=PUBLIC, html=True), name="public")