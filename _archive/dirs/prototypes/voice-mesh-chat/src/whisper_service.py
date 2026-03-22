"""
Minimal OpenAI-compatible transcription endpoint using faster-whisper.

Run:
  pip install fastapi uvicorn python-multipart faster-whisper
  uvicorn whisper_service:app --host 0.0.0.0 --port 8081

Then set in .env:
  STT_MODE=whisper-endpoint
  WHISPER_ENDPOINT=http://127.0.0.1:8081/v1/audio/transcriptions
"""

from fastapi import FastAPI, UploadFile, File, Form
from faster_whisper import WhisperModel
import tempfile
import os

app = FastAPI()
model = WhisperModel(os.getenv("WHISPER_MODEL", "large-v3"), device="auto", compute_type="int8")


@app.post("/v1/audio/transcriptions")
async def transcribe(file: UploadFile = File(...), model: str = Form(default="large-v3")):
    suffix = os.path.splitext(file.filename or "audio.webm")[-1] or ".webm"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name

    try:
        segments, _ = model.transcribe(tmp_path, vad_filter=True)
        text = " ".join(seg.text.strip() for seg in segments).strip()
        return {"text": text}
    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass
