"""
main.py: receives requests, checks the login, and hands each one to the right file.

    main.py     <- you are here (front door)
    chat_ai.py  typed chat (TEXT_MODEL) and spoken chat (VOICE_MODEL), streamed
    file_ai.py  pictures (VISION_MODEL) and documents (DOC_MODEL)

Install:  pip install fastapi "uvicorn[standard]" httpx python-multipart python-dotenv google-auth requests cachecontrol
Develop:  uvicorn main:app --reload             (also serves index.html at http://localhost:8000)
Live:     uvicorn main:app --workers 4          (several workers = several users at once)

Put these in a .env file next to this file (or in your host's environment):

  CF_ACCOUNT_ID=your_cloudflare_account_id
  CF_API_TOKEN=your_token_with_Workers_AI_permission

  # One model per task. Copy the names from Cloudflare's Workers AI model list.
  TEXT_MODEL=       # typed chat
  VOICE_MODEL=      # spoken chat (short, fast answers)
  VISION_MODEL=     # pictures and camera
  DOC_MODEL=        # explaining documents

  # Optional: a different model for one language (e.g. one that is better at Bengali).
  # Pattern is <TASK>_MODEL_<LANG>, with LANG = BN, HI or EN. Missing ones fall back to the names above.
  TEXT_MODEL_BN=
  VOICE_MODEL_BN=
  VISION_MODEL_BN=
  DOC_MODEL_BN=

  FIREBASE_PROJECT_ID=   # when set, only signed-in users can use the AI
  ALLOWED_ORIGINS=*      # only needed if the page is hosted somewhere else (comma separated)
"""
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

import cachecontrol
import requests
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from google.auth.transport import requests as g_requests
from google.oauth2 import id_token

load_dotenv()

import chat_ai  # noqa: E402  (after load_dotenv so it sees your .env)
import file_ai  # noqa: E402

PROJECT = os.environ.get("FIREBASE_PROJECT_ID", "")

# Google's login certificates are cached, so checking a login doesn't call Google every time.
_certs = g_requests.Request(session=cachecontrol.CacheControl(requests.Session()))


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await chat_ai.client.aclose()


app = FastAPI(lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("ALLOWED_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


def current_user(authorization: Optional[str] = Header(None)):
    if not PROJECT:  # no Firebase project set: open access (local testing only)
        return None
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Please sign in.")
    try:
        return id_token.verify_firebase_token(authorization[7:], _certs, audience=PROJECT)
    except Exception:
        raise HTTPException(401, "Your session has expired. Please sign in again.")


@app.post("/api/chat")  # typed text
async def chat(body: chat_ai.ChatIn, user=Depends(current_user)):
    return await chat_ai.chat_reply(body)


@app.post("/api/voice-chat")  # spoken text (already transcribed in the browser)
async def voice_chat(body: chat_ai.ChatIn, user=Depends(current_user)):
    return await chat_ai.voice_reply(body)


@app.post("/api/file")  # pictures and documents
async def file_task(
    file: UploadFile = File(...),
    task: str = Form(...),
    mode: str = Form("ask"),
    lang: str = Form("en"),
    user=Depends(current_user),
):
    return await file_ai.handle_file(file, task, mode, lang)


@app.get("/")
def home():
    return FileResponse(Path(__file__).with_name("index.html"))
