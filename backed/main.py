"""
main.py: receives requests, checks the login, and hands each one to the right file.

    main.py     <- front door
    chat_ai.py  typed chat (TEXT_MODEL) and spoken chat (VOICE_MODEL), streamed
    file_ai.py  pictures (VISION_MODEL) and documents (DOC_MODEL)

Install:  pip install -r requirements.txt
Develop:  uvicorn main:app --reload

Required deployment environment:
  CF_ACCOUNT_ID=your_cloudflare_account_id
  CF_API_TOKEN=your_token_with_Workers_AI_permission

Built-in model defaults (no model env vars required):
  TEXT_MODEL=@cf/openai/gpt-oss-120b
  VOICE_MODEL=@cf/zai-org/glm-4.7-flash
  VISION_MODEL=@cf/meta/llama-3.2-11b-vision-instruct
  VISION_FALLBACK_MODELS=@cf/qwen/qwen3.8-27b,@cf/meta/llama-4-scout-17b-16e-instruct (optional; these are the default fallbacks)
  DOC_MODEL=@cf/openai/gpt-oss-120b

Optional authentication and browser settings:
  FIREBASE_PROJECT_ID=your_firebase_project_id
  ALLOWED_ORIGINS=https://your-frontend.example
"""
import os
import logging
from contextlib import asynccontextmanager
from typing import Optional

import cachecontrol
import requests
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from google.auth.transport import requests as g_requests
from google.oauth2 import id_token

load_dotenv()

import chat_ai  # noqa: E402
import file_ai  # noqa: E402
import voice_ai  # noqa: E402

logger = logging.getLogger("tusu.auth")
PROJECT = os.environ.get("FIREBASE_PROJECT_ID", "").strip()
_certs = g_requests.Request(session=cachecontrol.CacheControl(requests.Session()))


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await chat_ai.client.aclose()
    await voice_ai.client.aclose()


app = FastAPI(title="Tusu AI API", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("ALLOWED_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


def current_user(authorization: Optional[str] = Header(None)):
    if not PROJECT:
        return None  # local/demo mode; set FIREBASE_PROJECT_ID to require sign-in
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Please sign in.")
    try:
        return id_token.verify_firebase_token(authorization[7:], _certs, audience=PROJECT)
    except Exception as exc:
        # Never log the bearer token. Keep only the exception type for diagnosis.
        logger.warning("Firebase ID token verification failed: %s", type(exc).__name__)
        raise HTTPException(401, "Sign-in verification failed. Please sign in again.")


@app.get("/")
def home():
    return {
        "name": "Tusu AI",
        "status": "online",
        "docs": "/docs",
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/chat")
async def chat(body: chat_ai.ChatIn, user=Depends(current_user)):
    return await chat_ai.chat_reply(body)


@app.post("/api/voice-chat")
async def voice_chat(body: chat_ai.ChatIn, user=Depends(current_user)):
    return await chat_ai.voice_reply(body)


@app.post("/api/voice/transcribe")
async def voice_transcribe(
    file: UploadFile = File(...),
    lang: str = Form("en"),
    user=Depends(current_user),
):
    audio = await file.read()
    try:
        text = await voice_ai.transcribe_audio(
            audio, file.filename or "speech.webm", file.content_type or "application/octet-stream", lang
        )
    finally:
        await file.close()
    return {"text": text}


class SpeakIn(BaseModel):
    text: str


@app.post("/api/voice/speak")
async def voice_speak(body: SpeakIn, user=Depends(current_user)):
    from fastapi.responses import Response
    audio = await voice_ai.synthesize_text(body.text)
    return Response(content=audio, media_type="audio/mpeg", headers={"Cache-Control": "no-store"})


@app.post("/api/file")
async def file_task(
    file: UploadFile = File(...),
    task: str = Form(...),
    mode: str = Form("ask"),
    lang: str = Form("en"),
    user=Depends(current_user),
):
    return await file_ai.handle_file(file, task, mode, lang)
