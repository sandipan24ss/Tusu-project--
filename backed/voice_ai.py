"""Secure ElevenLabs speech services for Tusu AI.

The API key and default voice stay on the server. The browser only calls
Tusu's authenticated FastAPI endpoints.
"""
import os

import httpx
from fastapi import HTTPException

API_KEY = os.getenv("ELEVENLABS_API_KEY", "").strip()
VOICE_ID = os.getenv("ELEVENLABS_VOICE_ID", "JBFqnCBsd6RMkjVDRZzb").strip()
STT_MODEL_ID = os.getenv("ELEVENLABS_STT_MODEL_ID", "scribe_v2").strip()
TTS_MODEL_ID = os.getenv("ELEVENLABS_TTS_MODEL_ID", "eleven_flash_v2_5").strip()

client = httpx.AsyncClient(
    base_url="https://api.elevenlabs.io/v1",
    timeout=httpx.Timeout(60.0, connect=10.0),
    limits=httpx.Limits(max_connections=30, max_keepalive_connections=10),
)


def _headers() -> dict:
    if not API_KEY:
        raise HTTPException(503, "Voice service is not configured on the server.")
    return {"xi-api-key": API_KEY}


async def transcribe_audio(audio: bytes, filename: str, content_type: str, language: str) -> str:
    if not audio:
        raise HTTPException(400, "No audio was received.")
    if len(audio) > 15 * 1024 * 1024:
        raise HTTPException(413, "Audio is too large. Please record a shorter message.")

    data = {"model_id": STT_MODEL_ID}
    if language in {"en", "hi", "bn"}:
        data["language_code"] = language

    try:
        response = await client.post(
            "/speech-to-text",
            headers=_headers(),
            data=data,
            files={"file": (filename or "speech.webm", audio, content_type or "application/octet-stream")},
        )
    except httpx.TimeoutException:
        raise HTTPException(504, "Speech recognition timed out. Please try again.")
    except httpx.HTTPError:
        raise HTTPException(502, "Could not reach the speech recognition service.")

    if response.status_code >= 400:
        if response.status_code in (401, 403):
            raise HTTPException(502, "ElevenLabs rejected the server credentials or account permissions.")
        if response.status_code == 429:
            raise HTTPException(429, "Voice service is busy. Please try again shortly.")
        raise HTTPException(502, "Speech recognition failed. Please try again.")
    try:
        text = response.json().get("text", "").strip()
    except ValueError:
        raise HTTPException(502, "Speech recognition returned an invalid response.")
    return text


async def synthesize_text(text: str) -> bytes:
    text = text.strip()
    if not text:
        raise HTTPException(400, "There is no text to speak.")
    if len(text) > 4000:
        raise HTTPException(413, "Please request a shorter spoken response.")

    if not VOICE_ID:
        raise HTTPException(503, "No ElevenLabs voice is configured on the server.")

    try:
        response = await client.post(
            f"/text-to-speech/{VOICE_ID}",
            params={"output_format": "mp3_44100_128"},
            headers={**_headers(), "Content-Type": "application/json"},
            json={"text": text, "model_id": TTS_MODEL_ID},
        )
    except httpx.TimeoutException:
        raise HTTPException(504, "Speech generation timed out. Please try again.")
    except httpx.HTTPError:
        raise HTTPException(502, "Could not reach the speech generation service.")

    if response.status_code >= 400:
        if response.status_code in (401, 403):
            raise HTTPException(502, "ElevenLabs rejected the server credentials or account permissions.")
        if response.status_code == 429:
            raise HTTPException(429, "Voice service is busy. Please try again shortly.")
        raise HTTPException(502, "Speech generation failed. Please try again.")
    return response.content
