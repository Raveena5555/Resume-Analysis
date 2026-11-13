# AI Resume Analyzer (RAG) - FastAPI + PostgreSQL/pgvector

Upload resumes (PDF/DOCX) -> extract structured info (name, email, phone, current company, title,
experience, skills, projects, education) -> store in PostgreSQL + pgvector (RAG chunks) -> paste a Job
Description -> get a ranked, explained shortlist. Each HR user only sees their own data.

## Architecture

```
Browser (frontend/index.html, served by FastAPI)
   |  REST + JWT
Controllers (app/controllers)   HTTP only: validate input, call service, shape response
   |
Services (app/services)         business logic: parse, extract, chunk, embed, retrieve, score, explain
   |
Repositories (app/repositories) ONLY layer that runs SQL; every query is scoped by hr_id
   |
PostgreSQL + pgvector           users, resumes, candidates, resume_chunks (vectors), jobs, match_results
```

**RAG flow**
1. *Ingest* (background task): file -> parser (PyMuPDF / python-docx) -> hybrid extraction
   (regex + skill dictionary + section heuristics, optionally refined by an LLM with schema validation)
   -> section chunks -> local embeddings (MiniLM, 384-d) -> pgvector (HNSW index, cosine).
2. *Retrieve*: JD is analysed (must-have / nice-to-have skills, min experience), embedded, and the nearest
   chunks are fetched **filtered by hr_id**.
3. *Score*: `final = 0.50 semantic + 0.35 skill overlap + 0.15 experience fit`.
4. *Generate*: a grounded 2-sentence explanation per top candidate (LLM if key set, template otherwise).

Works fully offline without any API key. Set `ANTHROPIC_API_KEY` in `.env` to enable LLM extraction
and explanations.

## Requirements
- Python 3.10+ (3.11 recommended)
- A local PostgreSQL 15/16/17/18 with the pgvector extension installed (e.g. `sudo apt install postgresql-18-pgvector`)
- VS Code with the Python extension

## Run (VS Code)

```bash
# 1. open this folder in VS Code, then in the terminal:
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 2. prepare the local PostgreSQL database (once)
sudo apt install postgresql-18-pgvector   # match your PostgreSQL version
psql -U postgres -h localhost -c "CREATE DATABASE resume_ai;"   # skip if it already exists

# 3. config (already copied once; edit if needed)
cp .env.example .env                  # Windows: copy .env.example .env

# 4. start the API
uvicorn app.main:app --reload --port 8000
```
Or press **F5** in VS Code (config in `.vscode/launch.json`).

- App UI: http://localhost:8000
- Swagger docs: http://localhost:8000/docs
- Health: http://localhost:8000/health

The first resume upload downloads the embedding model (~90 MB) once; it is cached afterwards.
Tables and the `vector` extension are created automatically at startup.

## Using it
1. Sign up as HR user A, upload resumes, open a candidate to see extracted details and the
   "current major requirements" (suggested role + skill gap).
2. Jobs tab: paste a JD, save, click **Shortlist candidates**.
3. Sign up as HR user B in another browser/profile: you will see none of A's data.

## Tests
```bash
pytest -q
```
(The unit tests cover extraction, skill normalisation, JD analysis and role suggestion; no DB needed.)

## API summary (`/api/v1`)
| Method | Path | Purpose |
|---|---|---|
| POST | /auth/signup, /auth/login | register / login (JWT) |
| GET | /auth/me | current HR |
| POST | /resumes | upload one or many (202, async) |
| GET | /resumes/{id}/status | PENDING / PROCESSING / COMPLETED / FAILED |
| GET | /candidates?search=&skill= | list own candidates |
| GET/DELETE | /candidates/{id} | detail / delete (file + vectors removed) |
| POST/GET | /jobs, /jobs/{id} | create (auto-analyses JD) / read |
| POST | /jobs/{id}/shortlist?top_k=10 | run RAG shortlist |
| GET | /jobs/{id}/matches | last results |

## Project layout
```
app/
  main.py            app factory, error handler, static frontend
  core/              config, database, security (JWT/bcrypt), exceptions
  models/            SQLAlchemy models (incl. pgvector column + HNSW index)
  schemas/           Pydantic request/response models
  controllers/       routers + dependency wiring (deps.py)
  services/          parser, extraction, skills catalog, chunking, embedding, llm, roles, jobs, matching
  repositories/      DB access (hr_id-scoped)
frontend/index.html  single-page UI
tests/               pytest
```

## Known POC limits / production next steps
- Background processing uses FastAPI `BackgroundTasks`; use Celery/RQ + Redis for retries at scale.
- Scanned/image PDFs need OCR (Tesseract) - not included.
- Use Alembic migrations instead of `create_all`; add refresh tokens, rate limiting, HTTPS (Nginx), S3 for files.
- Rule-based name/company extraction is heuristic; enabling the LLM improves accuracy.
- Role requirements come from a curated map, not live job-market data.
- AI ranking is advisory; keep a human in the loop and do not score on protected attributes.
