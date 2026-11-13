"""Small, provider-compatible chat client used when a request is not a laptop command."""
import json
import os
import urllib.error
import urllib.request


SYSTEM_PROMPT = """You are Jarvis, a helpful personal AI assistant running locally on the user's laptop.
Reply naturally in the same language as the user (Hindi/Hinglish/English are all fine).
Answer questions accurately and concisely. You cannot claim to have performed a laptop action unless
the local command system has already done it. This installation has no phone companion or WhatsApp
account integration: you cannot read WhatsApp messages or notifications, send replies, or place calls.
The user selected WhatsApp Desktop as the intended connection, but a Windows notification-listener
bridge has not been installed or granted permission. If asked to check WhatsApp, state that this
bridge is not configured and that you cannot see current notifications. Do not ask which device again,
and do not imply that checking the app manually gives Jarvis access. Do not provide private data,
passwords, or unsafe instructions."""


def is_configured() -> bool:
    return bool(os.getenv("OPENAI_API_KEY"))


def reply(message: str, conversation: list[dict] | None = None) -> str:
    """Call an OpenAI-compatible Chat Completions endpoint without exposing the key to the browser."""
    key = os.getenv("OPENAI_API_KEY", "")
    if not key:
        return "AI chat enable karne ke liye backend/.env me OPENAI_API_KEY add karo. Laptop commands bina AI key ke bhi chalenge."

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for item in (conversation or [])[-12:]:
        role, content = item.get("role"), item.get("content")
        if role in {"user", "assistant"} and isinstance(content, str) and content.strip():
            messages.append({"role": role, "content": content.strip()[:4000]})
    messages.append({"role": "user", "content": message})
    payload = json.dumps({
        "model": os.getenv("OPENAI_MODEL", "openai/gpt-oss-20b"),
        "messages": messages,
        "temperature": 0.6,
    }).encode("utf-8")
    base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    request = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=payload,
        # Some API edge layers reject urllib's default user agent on POST.
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "User-Agent": "Jarvis-Local-Assistant/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=45) as response:
            data = json.loads(response.read().decode("utf-8"))
        content = data["choices"][0]["message"]["content"]
        return content.strip() if isinstance(content, str) and content.strip() else "AI se empty reply mila. Dobara poochho."
    except urllib.error.HTTPError as error:
        # Surface the provider's safe diagnostic (for example, invalid key or
        # unsupported model) instead of hiding every issue behind one message.
        detail = ""
        try:
            payload = json.loads(error.read().decode("utf-8"))
            problem = payload.get("error", "")
            detail = problem.get("message", "") if isinstance(problem, dict) else str(problem)
        except (json.JSONDecodeError, UnicodeDecodeError, AttributeError, TypeError):
            pass
        suffix = f" Details: {detail}" if detail else " API key aur model check karo."
        return f"AI service error ({error.code}).{suffix}"
    except (urllib.error.URLError, TimeoutError):
        return "AI service se connect nahi ho paya. Internet connection check karo."
    except (KeyError, IndexError, json.JSONDecodeError):
        return "AI response samajh nahi aaya. Dobara try karo."


def generate_code(prompt: str) -> str:
    """Generate source text for a user-requested file; caller must confirm before saving."""
    key = os.getenv("OPENAI_API_KEY", "")
    if not key:
        raise RuntimeError("Code generate karne ke liye backend/.env me OPENAI_API_KEY set karo.")
    system = (
        "Generate the complete source file requested by the user. Return only file contents, "
        "without Markdown fences or explanations. Do not include secrets or destructive setup commands."
    )
    payload = json.dumps({
        "model": os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
        "temperature": 0.2,
    }).encode("utf-8")
    base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    request = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=payload,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json", "User-Agent": "Jarvis-Local-Assistant/1.0"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            data = json.loads(response.read().decode("utf-8"))
        content = data["choices"][0]["message"]["content"]
        if not isinstance(content, str) or not content.strip():
            raise RuntimeError("AI se empty code mila.")
        content = content.strip()
        if len(content) > 40000:
            raise RuntimeError("Generated code 40,000 characters se bada hai; chhota scope bolo.")
        return content
    except urllib.error.HTTPError as error:
        raise RuntimeError(f"AI service error ({error.code}); API key/model check karo.") from error
    except (urllib.error.URLError, TimeoutError) as error:
        raise RuntimeError("AI service se connect nahi ho paya. Internet connection check karo.") from error
    except (KeyError, IndexError, json.JSONDecodeError) as error:
        raise RuntimeError("AI response samajh nahi aaya.") from error
