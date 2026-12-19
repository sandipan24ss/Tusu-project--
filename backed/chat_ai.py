""" 
chat_ai.py: typed and spoken conversation plus shared Cloudflare helpers.

Typed chat  -> TEXT_MODEL (streamed)
Spoken chat -> VOICE_MODEL (streamed, short answers)
"""
import json
import os

import httpx
from dotenv import load_dotenv
from fastapi import HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

load_dotenv()

ACCOUNT = os.environ.get("CF_ACCOUNT_ID", "")
CF = f"https://api.cloudflare.com/client/v4/accounts/{ACCOUNT}/ai"
HEADERS = {"Authorization": f"Bearer {os.environ.get('CF_API_TOKEN', '')}"}
LANGS = {"en": "English", "bn": "Bengali (বাংলা)", "hi": "Hindi (हिन्दी)"}

# Defaults are overridable in the deployment environment. Keep secrets in env vars;
# model identifiers are public configuration, not credentials.
DEFAULT_MODELS = {
    "TEXT": "@cf/openai/gpt-oss-120b",
    "VOICE": "@cf/zai-org/glm-4.7-flash",
    "VISION": "@cf/meta/llama-3.2-11b-vision-instruct",
    "DOC": "@cf/openai/gpt-oss-120b",
}

# One shared connection pool for the whole app. main.py closes it on shutdown.
client = httpx.AsyncClient(
    timeout=httpx.Timeout(90.0, connect=10.0),
    limits=httpx.Limits(max_connections=100, max_keepalive_connections=20),
)


# ---------- shared helpers (file_ai.py uses these too) ----------
def system_prompt(lang: str, spoken: bool = False) -> str:
    text = (
        "You are a patient, friendly assistant inside an accessibility app. Many users are blind, "
        "have low vision, or find reading hard. Use plain, simple words and short sentences. "
        "Do not use markdown, bullet symbols, tables or emoji. "
        f"Always reply in {LANGS.get(lang, 'English')}, using its own script, "
        "unless you are asked to read text out exactly as written."
    )
    if spoken:
        text += " Your answer will be spoken aloud, so use one to three short sentences."
    return text


def model_for(task: str, lang: str) -> str:
    """Resolve language override, task override, then the built-in default."""
    task = task.upper()
    name = (
        os.environ.get(f"{task}_MODEL_{lang.upper()}")
        or os.environ.get(f"{task}_MODEL")
        or DEFAULT_MODELS.get(task)
    )
    if not name:
        raise HTTPException(500, f"No model configured for {task}.")
    return name


def cf_error(data: dict) -> str:
    errors = data.get("errors") or []
    return errors[0].get("message", "AI request failed.") if errors else "AI request failed."


def reply_text(out: dict) -> str:
    """Different models answer in different shapes; handle both."""
    if out.get("response"):
        return str(out["response"]).strip()
    choices = out.get("choices") or []
    return ((choices[0].get("message") or {}).get("content") or "").strip() if choices else ""


async def cf_run(model: str, payload: dict) -> dict:
    r = await client.post(f"{CF}/run/{model}", headers=HEADERS, json=payload)
    try:
        data = r.json()
    except ValueError:
        raise HTTPException(502, "AI request failed.")
    if not data.get("success"):
        raise HTTPException(502, cf_error(data))
    return data["result"]


# ---------- chat ----------
class Msg(BaseModel):
    role: str
    content: str


class ChatIn(BaseModel):
    messages: list[Msg]
    lang: str = "en"


def clean(messages: list[Msg]) -> list:
    return [
        {"role": "user" if m.role == "user" else "assistant", "content": m.content[:4000]}
        for m in messages
        if m.content.strip()
    ][-12:]


async def stream_reply(task: str, body: ChatIn, spoken: bool, max_tokens: int) -> StreamingResponse:
    payload = {
        "messages": [{"role": "system", "content": system_prompt(body.lang, spoken)}] + clean(body.messages),
        "max_tokens": max_tokens,
        "stream": True,
    }
    req = client.build_request("POST", f"{CF}/run/{model_for(task, body.lang)}", headers=HEADERS, json=payload)
    r = await client.send(req, stream=True)
    if r.status_code != 200:
        raw = await r.aread()
        await r.aclose()
        try:
            msg = cf_error(json.loads(raw))
        except ValueError:
            msg = "AI request failed."
        raise HTTPException(502, msg)

    async def pieces():
        try:
            async for line in r.aiter_lines():
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    obj = json.loads(data)
                except ValueError:
                    continue
                delta = ((obj.get("choices") or [{}])[0].get("delta") or {}).get("content")
                piece = obj.get("response") or delta or ""
                if piece:
                    yield piece
        finally:
            await r.aclose()

    return StreamingResponse(
        pieces(),
        media_type="text/plain; charset=utf-8",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


async def chat_reply(body: ChatIn) -> StreamingResponse:
    return await stream_reply("TEXT", body, spoken=False, max_tokens=600)


async def voice_reply(body: ChatIn) -> StreamingResponse:
    return await stream_reply("VOICE", body, spoken=True, max_tokens=200)
