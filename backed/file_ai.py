"""
file_ai.py: pictures and documents.

Pictures  -> VISION_MODEL
Documents -> Cloudflare's document converter pulls out the text, then DOC_MODEL explains it
"""
import base64

from fastapi import HTTPException, UploadFile

from chat_ai import CF, HEADERS, cf_error, cf_run, client, model_for, reply_text, system_prompt

MAX_FILE = 10 * 1024 * 1024


async def run_vision(model: str, system: str, image: str, task: str) -> str:
    payload = {
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": task}],
        "image": image,
        "max_tokens": 700,
    }
    try:
        return reply_text(await cf_run(model, payload))
    except HTTPException as e:
        # Llama vision needs a one-time license acceptance per account; do it automatically.
        if any(w in str(e.detail).lower() for w in ("agree", "license", "5016")):
            await cf_run(model, {"prompt": "agree"})
            return reply_text(await cf_run(model, payload))
        raise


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
