"""
file_ai.py: pictures and documents.

Pictures  -> configured VISION_MODEL, then compatible vision fallbacks
Documents -> Cloudflare's document converter pulls out the text, then DOC_MODEL explains it
"""
import base64
import logging
import os

from fastapi import HTTPException, UploadFile

from chat_ai import CF, HEADERS, cf_run, client, model_for, reply_text, system_prompt

MAX_FILE = 10 * 1024 * 1024
logger = logging.getLogger("tusu.vision")

# These models are documented by Cloudflare as accepting image input.
DEFAULT_VISION_FALLBACKS = (
    "@cf/qwen/qwen3.8-27b",
    "@cf/meta/llama-4-scout-17b-16e-instruct",
)


def vision_models(primary: str) -> list[str]:
    """Return a de-duplicated primary + fallback chain, preserving configured order."""
    configured = os.environ.get("VISION_FALLBACK_MODELS", "")
    fallbacks = [item.strip() for item in configured.split(",") if item.strip()]
    if not configured.strip():
        fallbacks = list(DEFAULT_VISION_FALLBACKS)
    return list(dict.fromkeys([primary, *fallbacks]))


def is_non_answer(text: str) -> bool:
    """Reject empty output and model-license acknowledgement text as image analysis."""
    normalized = " ".join(text.lower().split())
    if not normalized:
        return True
    agreement_phrases = (
        "thank you for agreeing to this model's terms",
        "you may now use the model",
        "please agree to the model terms",
        "model agreement",
    )
    return any(phrase in normalized for phrase in agreement_phrases)


async def run_vision(primary: str, system: str, image: str, task: str) -> str:
    # Use the OpenAI-compatible multimodal message format supported by Cloudflare's
    # current vision models. Keeping image + text in one message works across models.
    payload = {
        "messages": [
            {"role": "system", "content": system},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": task or "Describe this image clearly and accurately."},
                    {"type": "image_url", "image_url": {"url": image}},
                ],
            },
        ],
        "max_tokens": 700,
    }

    failures: list[str] = []
    models = vision_models(primary)
    for index, model in enumerate(models):
        try:
            result = await cf_run(model, payload)
            answer = reply_text(result)
            if is_non_answer(answer):
                failures.append(f"{model}: returned no usable image description")
                logger.warning("Vision model %s returned a non-answer; trying fallback", model)
                continue
            if index:
                logger.info("Vision request succeeded with fallback model %s", model)
            return answer
        except HTTPException as exc:
            # Invalid credentials/account permissions cannot be repaired by changing models.
            if exc.status_code in (401, 403):
                raise
            failures.append(f"{model}: {exc.detail}")
            logger.warning(
                "Vision model %s failed (HTTP %s); trying fallback",
                model,
                exc.status_code,
            )

    raise HTTPException(
        502,
        "I couldn't analyze this image because all configured vision models failed. "
        "Please try again later or check your Cloudflare Workers AI model access.",
    )


async def extract_text(name: str, ctype: str, data: bytes) -> str:
    if ctype == "text/plain" or name.lower().endswith(".txt"):
        return data.decode("utf-8", errors="ignore")
    r = await client.post(
        f"{CF}/tomarkdown", headers=HEADERS, files={"files": (name, data, ctype or "application/octet-stream")}
    )
    items = r.json().get("result") or []
    if not items or items[0].get("format") == "error":
        raise HTTPException(422, "I can't read this kind of file. Try a PDF, Word or text file.")
    return items[0].get("data", "")


async def handle_file(file: UploadFile, task: str, mode: str, lang: str) -> dict:
    data = await file.read()
    if len(data) > MAX_FILE:
        raise HTTPException(413, "That file is too big. Please use one under 10 MB.")
    ctype = file.content_type or ""

    if ctype.startswith("image/"):
        image = f"data:{ctype};base64,{base64.b64encode(data).decode()}"
        return {"reply": await run_vision(model_for("VISION", lang), system_prompt(lang), image, task[:500])}

    text = (await extract_text(file.filename or "file", ctype, data)).strip()
    if not text:
        raise HTTPException(422, "I could not find any text in that file.")
    if mode == "read":  # "read aloud": no AI needed, just return the text
        return {"reply": text[:12000]}

    prompt = f"{task[:500]}\n\nDocument:\n{text[:12000]}"
    out = await cf_run(
        model_for("DOC", lang),
        {
            "messages": [{"role": "system", "content": system_prompt(lang)}, {"role": "user", "content": prompt}],
            "max_tokens": 700,
        },
    )
    return {"reply": reply_text(out)}
