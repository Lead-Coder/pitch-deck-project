import logging

from fastapi import FastAPI, File, HTTPException, UploadFile
from dotenv import load_dotenv

from app.inconsistency import find_candidates
from app.llm_extractor import explain_conflicts, extract_metrics
from app.pdf_extractor import extract_slides
from app.schemas import Analysis

load_dotenv()
app = FastAPI(title="PitchGuard", description="AI startup pitch deck analyzer")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/analyze", response_model=Analysis)
async def analyze(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Upload a PDF file")
    content = await file.read()
    if not content.startswith(b"%PDF"):
        raise HTTPException(status_code=400, detail="The uploaded file is not a valid PDF")
    try:
        slides = extract_slides(content)
        metrics = extract_metrics(file.filename, slides)
        inconsistencies = explain_conflicts(slides, find_candidates(metrics))
        return Analysis(filename=file.filename, metrics=metrics, inconsistencies=inconsistencies)
    except HTTPException:
        raise
    except Exception as exc:
        logging.exception("Pitch deck analysis failed")
        raise HTTPException(status_code=502, detail=f"Analysis failed: {exc}") from exc

