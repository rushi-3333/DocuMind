import os
import uuid
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from pdf_engine import PDFEngine

app = FastAPI(title="DocuMind", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in os.getenv(
        "FRONTEND_ORIGINS", "http://localhost:3000,http://localhost:5173,http://127.0.0.1:5173"
    ).split(",") if origin.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOADS_DIR = Path(tempfile.gettempdir()) / "pdf-uploads"
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)

engine = None


def get_engine() -> PDFEngine:
    global engine
    if engine is None:
        engine = PDFEngine()
    return engine


class AskRequest(BaseModel):
    session_id: str
    question: str


@app.get("/")
def root():
    return {"message": "DocuMind API", "docs": "/docs"}


@app.get("/api/health")
def configuration():
    configured = bool(os.getenv("GOOGLE_API_KEY"))
    return {"api": "ready", "gemini_configured": configured}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/upload")
async def upload_pdf(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided.")

    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    if file.size is not None and file.size > 4 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="PDF must be 4 MB or smaller.")
    if await file.read(5) != b"%PDF-":
        raise HTTPException(status_code=400, detail="The file is not a PDF.")
    await file.seek(0)
    if not os.getenv("GOOGLE_API_KEY") or os.getenv("GOOGLE_API_KEY") == "your_gemini_api_key_here":
        raise HTTPException(status_code=503, detail="AI service is not configured on this server.")

    file_id = str(uuid.uuid4())
    save_path = UPLOADS_DIR / f"{file_id}.pdf"

    try:
        with save_path.open("wb") as buffer:
            total = 0
            while chunk := await file.read(65536):
                total += len(chunk)
                if total > 4 * 1024 * 1024:
                    raise HTTPException(status_code=413, detail="PDF must be 4 MB or smaller.")
                buffer.write(chunk)

        result = get_engine().upload_pdf(str(save_path), file.filename)
        return {"success": True, "data": result}

    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Could not process this request. Check the PDF, session and model configuration.") from exc
    except Exception as exc:
        msg = str(exc)
        if "429" in msg or "quota" in msg.lower():
            raise HTTPException(
                status_code=429,
                detail=(
                    "Gemini API quota exceeded. Wait 1–2 minutes and try again. "
                    "If this keeps happening, check usage at https://ai.dev/rate-limit"
                ),
            ) from exc
        raise HTTPException(status_code=500, detail="Unable to complete the request. Check the server configuration.") from exc
    finally:
        if save_path.exists():
            save_path.unlink()


@app.post("/api/ask")
async def ask_question(body: AskRequest):
    if not os.getenv("GOOGLE_API_KEY"):
        raise HTTPException(status_code=503, detail="AI service is not configured.")
    if not body.question.strip() or len(body.question) > 4000:
        raise HTTPException(status_code=400, detail="Send a question of up to 4,000 characters.")
    try:
        result = get_engine().ask(body.session_id, body.question)
        return {"success": True, "data": result}
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Could not process this request. Check the PDF, session and model configuration.") from exc
    except Exception as exc:
        msg = str(exc)
        if "429" in msg or "quota" in msg.lower():
            raise HTTPException(
                status_code=429,
                detail="Gemini API quota exceeded. Wait 1–2 minutes and try again.",
            ) from exc
        raise HTTPException(status_code=500, detail="Unable to complete the request. Check the server configuration.") from exc


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
