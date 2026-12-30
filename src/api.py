
from pathlib import Path
def _find_web_dir() -> Path:
    here = Path(__file__).resolve().parent
    for cand in (here.parent / "web", here / "web", Path.cwd() / "web"):
        if (cand / "index.html").exists():
            return cand
    return here.parent / "web"

WEB_DIR = _find_web_dir()

from pathlib import Path

WEB_DIR = _find_web_dir()
"""Stateless FastAPI server for Pause ATS & Resume Relevance Auditor."""

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from src.analyzer import analyze_compatibility
from src.doc_parser import extract_text_from_upload

app = FastAPI(title="Pause | ATS & Resume Relevance Auditor")

class AuditRequest(BaseModel):
    cv_text: str
    jd_text: str

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/api/parse-resume")
async def parse_resume_upload(file: UploadFile = File(...)):
    """Extract plain text from an uploaded resume file transiently in RAM."""
    raw = await file.read()
    if len(raw) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Resume file exceeds 5 MB limit.")
    try:
        text = extract_text_from_upload(file.filename or "resume.txt", raw)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"filename": file.filename, "text": text}

@app.post("/api/audit")
def run_audit(req: AuditRequest):
    """Audit CV against target JD transiently in memory without logging or storage."""
    cv = req.cv_text.strip()
    jd = req.jd_text.strip()
    if len(cv) < 30 or len(jd) < 30:
        raise HTTPException(status_code=400, detail="Please provide both a CV and a job description (at least 30 characters each).")
    if len(cv) > 30000 or len(jd) > 30000:
        raise HTTPException(status_code=400, detail="Input exceeds 30,000 character limit.")
    return analyze_compatibility(cv, jd)

app.mount("/static", StaticFiles(directory=str(Path(__file__).resolve().parent.parent / "web")), name="static")

@app.get("/")
def home():
    return FileResponse(str(Path(__file__).resolve().parent.parent / "web" / "index.html"))
