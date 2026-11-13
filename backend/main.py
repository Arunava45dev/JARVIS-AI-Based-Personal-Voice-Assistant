import os
import re
import secrets
from datetime import datetime, timezone
from pathlib import Path
from time import monotonic
from typing import Any

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

load_dotenv(Path(__file__).resolve().parent / ".env")

try:  # Supports both `uvicorn main:app` and `uvicorn backend.main:app`.
    from .ai import generate_code, is_configured as ai_is_configured, reply as ai_reply
    from .commands import execute_confirmed, handle
    from .db import MONGO_URI, apps, client, contacts, history
except ImportError:  # pragma: no cover - used when launched inside backend/
    from ai import generate_code, is_configured as ai_is_configured, reply as ai_reply  # noqa: E402
    from commands import execute_confirmed, handle  # noqa: E402
    from db import MONGO_URI, apps, client, contacts, history  # noqa: E402

app = FastAPI(title="Jarvis")
PENDING_ACTIONS: dict[str, tuple[float, dict]] = {}
CONFIRMATION_TTL_SECONDS = 60

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def auth(x_api_key: str = Header(default="")):
    expected = os.getenv("JARVIS_API_KEY", "")
    if not expected:
        raise HTTPException(500, "JARVIS_API_KEY .env me set nahi hai")
    if not secrets.compare_digest(x_api_key, expected):
        raise HTTPException(
            401,
            "Invalid API key. frontend/.env ka VITE_API_KEY backend/.env ke JARVIS_API_KEY ke exactly same rakho, phir dono servers restart karo.",
        )


class CommandIn(BaseModel):
    # Defaults keep clients from older frontend builds compatible. Empty input
    # is handled below as a normal 400 response instead of a FastAPI 422.
    text: str = Field(default="", max_length=4000)
    conversation: Any = Field(default_factory=list)


class AppIn(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    path: str = Field(min_length=1, max_length=500)


class ContactIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    number: str = Field(min_length=7, max_length=25)


class ConfirmationIn(BaseModel):
    action_id: str = Field(min_length=16, max_length=128)


def parse_code_request(text: str) -> tuple[str, str] | None:
    """Recognize clear natural-language requests that name both task and output path."""
    raw = text.strip()
    patterns = (
        r"^(?:write|generate|create)\s+code\s+(?:for\s+)?(.+?)\s+(?:to|in|into)\s+(.+)$",
        r"^(.+?)\s+ka\s+code\s+(?:banao|likho)\s+(.+?\.[A-Za-z0-9]+)(?:\s+me)?\s+(?:save|likh do)(?:\s+karo)?$",
    )
    for pattern in patterns:
        match = re.match(pattern, raw, re.I)
        if match:
            task, target = match.groups()
            target = target.strip().strip('"').rstrip(".")
            task = task.strip()
            if task and target:
                return task, target
    return None


async def save_history(text: str, result: dict):
    try:
        await history.insert_one(
            {
                "text": text,
                "reply": result["reply"],
                "ok": result["ok"],
                "action": result["action"],
                "at": datetime.now(timezone.utc),
            }
        )
    except Exception:  # History is optional; controls should keep working offline.
        pass


@app.get("/api/health")
async def health():
    if not MONGO_URI:
        return {"status": "configuration_error", "mongo": "MONGO_URI is not configured"}
    try:
        await client.admin.command("ping")
        return {"status": "ok", "mongo": "connected"}
    except Exception as e:  # noqa: BLE001
        return {"status": "ok", "mongo": f"error: {e}"}


@app.post("/api/command", dependencies=[Depends(auth)])
async def command(body: CommandIn):
    text = body.text.strip()
    if not text:
        raise HTTPException(400, "Command text is required.")
    conversation = body.conversation if isinstance(body.conversation, list) else []
    code_request = parse_code_request(text)
    if code_request:
        task, target = code_request
        try:
            code = await run_in_threadpool(generate_code, f"Write a complete source file for this request: {task}. Target path: {target}.")
            path = Path(os.path.expandvars(os.path.expanduser(target))).resolve()
            preview = code[:700] + ("…" if len(code) > 700 else "")
            exists_note = "Existing file content will be replaced." if path.exists() else "A new file will be created."
            result = {
                "ok": True,
                "reply": f"Code tayyar hai: {path}\n{exists_note}\nPreview:\n{preview}\n\nConfirm karne par save karke VS Code (agar installed ho) me kholunga.",
                "action": "write_code",
                "requires_confirmation": True,
                "operation": {"kind": "write_file", "path": str(path), "content": code},
            }
        except RuntimeError as error:
            result = {"ok": False, "reply": str(error), "action": "write_code"}
    else:
        try:
            custom = {d["name"]: d["path"] async for d in apps.find({}, {"_id": 0})}
            saved_contacts = {d["name"]: d["number"] async for d in contacts.find({}, {"_id": 0})}
        except Exception:  # MongoDB may be unavailable; built-in controls still work.
            custom = {}
            saved_contacts = {}
        result = await run_in_threadpool(handle, text, custom, saved_contacts)
        # Built-in commands always win. Everything else becomes a normal AI chat.
        if not result["ok"]:
            answer = await run_in_threadpool(ai_reply, text, conversation)
            result = {"ok": ai_is_configured(), "reply": answer, "action": "ai_chat"}
    contact = result.pop("contact", None)
    if result.get("action") == "save_contact" and contact:
        try:
            await contacts.update_one({"name": contact["name"]}, {"$set": contact}, upsert=True)
        except Exception:
            return {"ok": False, "reply": "Contact save nahi ho saka. MongoDB connection check karo.", "action": "save_contact"}
    if result.pop("requires_confirmation", False):
        operation = result.pop("operation")
        PENDING_ACTIONS.clear()
        action_id = secrets.token_urlsafe(32)
        PENDING_ACTIONS[action_id] = (monotonic() + CONFIRMATION_TTL_SECONDS, operation)
        result["requires_confirmation"] = True
        result["action_id"] = action_id
        return result
    await save_history(text, result)
    return result


@app.post("/api/command/confirm", dependencies=[Depends(auth)])
async def confirm_command(body: ConfirmationIn):
    pending = PENDING_ACTIONS.pop(body.action_id, None)
    if not pending:
        raise HTTPException(404, "Confirmation request not found or already used.")
    expires_at, operation = pending
    if monotonic() > expires_at:
        raise HTTPException(410, "Confirmation request expired. Command dobara bolo.")
    result = await run_in_threadpool(execute_confirmed, operation)
    await save_history(f"Confirmed: {result['action']}", result)
    return result


@app.get("/api/history", dependencies=[Depends(auth)])
async def get_history(limit: int = 20):
    limit = max(1, min(limit, 100))
    cur = history.find({}, {"_id": 0}).sort("at", -1).limit(limit)
    items = await cur.to_list(length=limit)
    for i in items:
        i["at"] = i["at"].isoformat()
    return items


@app.get("/api/apps", dependencies=[Depends(auth)])
async def list_apps():
    return await apps.find({}, {"_id": 0}).to_list(length=200)


@app.post("/api/apps", dependencies=[Depends(auth)])
async def add_app(body: AppIn):
    path = body.path.strip().strip('"')
    name = body.name.strip().lower()
    if not name:
        raise HTTPException(400, "App ka naam khaali nahi ho sakta")
    if not os.path.isfile(path):
        raise HTTPException(400, "Ye file path exist nahi karta (full path do, .exe wala)")
    await apps.update_one({"name": name}, {"$set": {"name": name, "path": path}}, upsert=True)
    return {"ok": True, "name": name}


@app.delete("/api/apps/{name}", dependencies=[Depends(auth)])
async def delete_app(name: str):
    await apps.delete_one({"name": name.lower()})
    return {"ok": True}


@app.get("/api/contacts", dependencies=[Depends(auth)])
async def list_contacts():
    return await contacts.find({}, {"_id": 0}).to_list(length=200)


@app.post("/api/contacts", dependencies=[Depends(auth)])
async def add_contact(body: ContactIn):
    name = body.name.strip().lower()
    number = "".join(char for char in body.number if char.isdigit())
    if not name or not 7 <= len(number) <= 15:
        raise HTTPException(400, "Valid contact name aur phone number do, country code ke saath.")
    await contacts.update_one({"name": name}, {"$set": {"name": name, "number": number}}, upsert=True)
    return {"ok": True, "name": name}


@app.delete("/api/contacts/{name}", dependencies=[Depends(auth)])
async def delete_contact(name: str):
    await contacts.delete_one({"name": name.lower()})
    return {"ok": True}
