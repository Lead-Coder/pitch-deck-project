# PitchGuard – AI Startup Pitch Deck Analyzer

PitchGuard extracts one text record per PDF page with PyMuPDF, asks OpenAI to identify revenue, users/customers, and funding ask, and checks differing numeric claims for possible inconsistencies. Each reported claim includes a page reference and supporting context. The LLM filters out differences explained by time periods or projections.

## Requirements

- Python 3.10+
- A Groq API key (default) or OpenAI API key

## Install

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Put your rotated Groq key in `.env` as `GROQ_API_KEY=...` or set it in your shell. The default Groq model is `openai/gpt-oss-20b`; change it with `GROQ_MODEL`. Alternatively, set `OPENAI_API_KEY` and `OPENAI_MODEL` to use OpenAI. `.env` is loaded by the app and ignored by Git.

## Run locally

In one terminal, start the API:

```powershell
uvicorn app.main:app --reload
```

In a second terminal, start the Streamlit frontend:

```powershell
streamlit run frontend/streamlit_app.py
```

Open the Streamlit URL printed in the terminal, upload a PDF, and download the structured JSON. The API docs are at `http://localhost:8000/docs`.

## API

`POST /analyze` accepts a multipart form field named `file` containing a PDF and returns JSON with `filename`, `metrics`, and `inconsistencies`. Each page is treated as a slide. Metrics use `value: "not stated"` with a null slide when the deck provides no evidence.

## Sample deck

The FundingHero sample deck is in `sample_data/FundingHero Pitch Deck Canvas.pdf`. To generate an actual sample analysis after configuring the API key and starting FastAPI:

```powershell
curl.exe -sS -X POST -F "file=@sample_data/FundingHero Pitch Deck Canvas.pdf;type=application/pdf" http://localhost:8000/analyze -o sample_output/fundinghero_analysis.json
```

The checked-in sample output should be produced by this command; do not hand-edit it or substitute illustrative values.
