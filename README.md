# ComplaintIQ

**AI that classifies customer complaints, drafts cited replies from help documents using RAG (pgvector), and escalates uncertain or urgent cases to a human reviewer.**

![ComplaintIQ screenshot](docs/home.png)
![ComplaintIQ screenshot](docs/complaint.png)
> Demo project built on public data. Not affiliated with any bank. Drafts are suggestions and must be reviewed by a person.

---

## The problem

A financial company receives hundreds of complaints a day. Staff read each one, work out what it is about, check the policy pages, and write a reply. It is slow, repetitive, and easy to get wrong. Urgent cases (fraud, frozen accounts, foreclosure) can get buried in the pile.

## What ComplaintIQ does

Paste a complaint and get back:

- a **category** (credit card, mortgage, bank account, and so on)
- an **urgency** flag
- a **draft reply** that uses only facts from an official help page
- the **source page** it used
- a **decision**: *ready for approval*, or *escalate to a human* with the reasons

The system only drafts a reply when it is confident. Everything else goes to a person, clearly marked.

## How it works

```mermaid
flowchart TD
    A[Complaint text] --> B[Embed the complaint]
    B --> C[Search help-page chunks in Supabase pgvector<br/>top 3 by cosine similarity]
    C --> D[LLM: category, urgency,<br/>can the excerpts answer this?, draft reply]
    D --> E{Safety gate<br/>plain code}
    E -->|not urgent, answerable,<br/>score >= 0.66| F[Ready for approval]
    E -->|urgent, or not answerable,<br/>or score < 0.66| G[Escalate to a human]
```

1. **Retrieve.** The complaint is embedded (`gemini-embedding-2`, 768 dimensions) and compared with 92 help-page chunks stored in Postgres with pgvector.
2. **Judge and draft.** A Gemini Flash-Lite model reads the complaint and the top 3 chunks and returns structured JSON: category, urgency, whether an excerpt really answers the complaint, and a short draft that may only use facts from that excerpt.
3. **Gate.** Plain, testable code makes the final decision. A complaint is *ready for approval* only if it is not urgent, the LLM says the excerpt answers it, and the best match score is at least 0.66.
4. **Backup urgency rule.** A small keyword list (fraud, unauthorized, foreclosure, and so on) also marks a complaint urgent, so a missed emergency is less likely.

### Decision table

| Condition | Result |
|---|---|
| Urgent (LLM or keyword) | Escalate, with the draft shown as a head start |
| Not answerable from the help pages | Escalate, no draft |
| Best match score below 0.66 | Escalate, no draft |
| Not urgent, answerable, score at least 0.66 | **Ready for approval** (a person still reviews it) |

## Evaluation

Run on **92 complaints**: 84 real CFPB complaints plus 8 out-of-scope complaints (landlord, airline, health insurance, and so on) that the system should refuse to answer.

| Check | Result |
|---|---|
| Category accuracy (84 real complaints) | **93%** |
| Urgent complaints flagged | **23 of 24** |
| Urgent complaints sent as routine "ready" replies | **0** |
| Unanswerable complaints correctly escalated | **18 of 19** |
| Wrong confident replies sent for approval | **1** (saved in `eval/failures.csv`) |
| Answerable, non-urgent complaints that reached "ready for approval" | 36 of 54 |
| Of those, cited the expected help page | 34 of 36 |
| Complaints flagged urgent | 40, of which 23 were truly urgent (17 false alarms) |
| Average time per complaint | 8.5 s (local run on free-tier APIs) |

The 17 false urgent alarms are a deliberate trade-off: a calm complaint wrongly flagged costs a person a few seconds, while a missed emergency costs far more.

### How the test set was built

1. 500 real complaints were sampled from the public CFPB complaint database (Hugging Face copy), balanced across 7 categories.
2. 100 were drawn for the test set and labelled with LLM suggestions (category, urgency, answerable, best source).
3. Urgency was re-labelled with a tighter written rule after manual review showed the first rule flagged 54% of complaints as urgent.
4. Only complaints where the CFPB label and the LLM agreed on the category were kept, leaving 84.

## Design decisions worth knowing

- **Similarity score alone is not enough.** A mortgage complaint about a misapplied payment matched a page about tax bills with a score of 0.734, higher than many correct matches. That is why the gate also needs the LLM to confirm that the excerpt answers the complaint.
- **The threshold was measured, not guessed.** Relevant queries scored 0.69 to 0.76 and unrelated ones 0.49 to 0.63. Edge cases such as a landlord complaint scored 0.627, so the threshold was raised from 0.62 to 0.66.
- **`gemini-embedding-2` merges a list of texts into one vector.** Batching returned one embedding for three inputs, so texts are embedded one per call.
- **Query and document prefixes.** This model expects the task to be written into the text (`task: question answering | query: ...` and `title: ... | text: ...`), not passed as a separate option.
- **The final decision is plain code, not the LLM.** `core/gate.py` has unit tests for every rule.
- **No drafts below the threshold.** Even if the LLM claims it can answer, a weak match produces no draft.

## Limitations

- The urgency, answerable, and expected-source labels were suggested by an LLM and spot-checked by hand, so they are not perfect ground truth.
- The test set keeps only complaints where CFPB and the LLM agreed on the category, so the 93% category accuracy is somewhat optimistic.
- Out-of-scope testing used only 8 hand-written examples.
- The help pages are public CFPB consumer guidance, not one bank's own policies. A real deployment would load that bank's documents.
- 0.66 is tuned on a small set. It should be re-tuned on a larger one.
- Human review is shown in the interface, but there is no persistent review queue yet.

## Tech stack

Python, FastAPI, Supabase Postgres with pgvector, Google Gemini API (`gemini-embedding-2` and a Flash-Lite model), plain HTML/CSS/JavaScript front end, pytest. No local models.

## Project structure

```
api/index.py          FastAPI app: POST /api/process, GET /api/health, serves public/
core/                 embed, retrieve, llm, analyze (the pipeline), gate (decision rules),
                      chunking, db, thresholds, config
scripts/              build_index, load_complaints, fetch_help_docs, golden-set builders,
                      run_eval, error_analysis, and small check scripts
data/help_docs/       20 CFPB help pages saved as text (line 1 is the source URL)
data/complaints_sample.csv   500 sampled complaints
eval/                 golden_final.csv (test set), results.csv, failures.csv
public/               index.html, style.css, app.js
tests/                unit tests (gate rules, chunking, data checks)
```

## Run it locally

1. **Install**

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    Mac/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
```

2. **Configure.** Copy `.env.example` to `.env` and fill it in:

```
GEMINI_API_KEY=
DATABASE_URL=          # Supabase Postgres connection string
EMBED_MODEL=gemini-embedding-2
EMBED_DIM=768
LLM_MODEL=             # exact Gemini Flash-Lite model ID from Google AI Studio
```

3. **Create the table.** Run this in the Supabase SQL editor:

```sql
create extension if not exists vector;

create table if not exists help_chunks (
  id bigserial primary key,
  source text not null,
  chunk_index int not null,
  content text not null,
  embedding vector(768)
);

alter table help_chunks enable row level security;
```

4. **Build the index** (chunks the help pages and stores their embeddings):

```bash
python -m scripts.build_index
```

5. **Start the app**

```bash
python -m uvicorn api.index:app --reload
```

Open http://127.0.0.1:8000.

6. **Run the tests and the evaluation**

```bash
python -m pytest -q
python -m scripts.run_eval
```

The evaluation takes about 10 minutes because it pauses between calls to stay inside free-tier rate limits.

## Reproduce the data (optional)

```bash
python -m scripts.fetch_help_docs        # download help pages listed in data/help_urls.txt
python -m scripts.load_complaints        # sample 500 CFPB complaints
python -m scripts.make_golden_draft      # draw 100 for the test set
python -m scripts.suggest_labels         # LLM-suggested labels
python -m scripts.relabel_urgent         # stricter urgency rule
python -m scripts.make_golden_final      # final test set
```

## Future work

- Persistent review queue with approve, edit, and reject actions
- Separate queues for urgent complaints and complaints with no matching help page
- Tune the urgency keywords to cut false alarms
- A larger and independently labelled test set
- Load one company's own policy documents instead of public guidance
- Deploy a public demo with rate limiting

## Data and credits

Complaint data comes from the public CFPB Consumer Complaint Database. Help pages come from public consumer guidance on consumerfinance.gov. Complaint text contains `XXXX` where the CFPB redacts personal details.
