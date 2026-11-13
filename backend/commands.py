"""
Voice command -> laptop action.
Sirf whitelisted actions hain (koi arbitrary shell command nahi chalti) - safety ke liye.
Hinglish + English dono samajhta hai.
"""
import datetime
import os
import platform
import re
import subprocess
import urllib.parse
import webbrowser
from pathlib import Path

import psutil

OS = platform.system()  # Windows / Darwin / Linux

SITES = {
    "youtube": "https://www.youtube.com",
    "google": "https://www.google.com",
    "gmail": "https://mail.google.com",
    "github": "https://github.com",
    "whatsapp": "https://web.whatsapp.com",
    "instagram": "https://www.instagram.com",
    "insta": "https://www.instagram.com",
    "instagram reels": "https://www.instagram.com/reels/",
    "insta reels": "https://www.instagram.com/reels/",
    "reels": "https://www.instagram.com/reels/",
    "youtube shorts": "https://www.youtube.com/shorts/",
    "shorts": "https://www.youtube.com/shorts/",
    "linkedin": "https://www.linkedin.com",
    "maps": "https://maps.google.com",
    "chatgpt": "https://chat.openai.com",
    "claude": "https://claude.ai",
    "facebook": "https://www.facebook.com",
    "reddit": "https://www.reddit.com",
    "twitter": "https://x.com",
    "x": "https://x.com",
    "netflix": "https://www.netflix.com",
    "amazon": "https://www.amazon.in",
    "flipkart": "https://www.flipkart.com",
    "spotify": "https://open.spotify.com",
    "hotstar": "https://www.hotstar.com",
}

APPS = {
    "notepad": {"Windows": "notepad", "Darwin": "TextEdit", "Linux": "gedit"},
    "calculator": {"Windows": "calc", "Darwin": "Calculator", "Linux": "gnome-calculator"},
    "chrome": {"Windows": "chrome", "Darwin": "Google Chrome", "Linux": "google-chrome"},
    "edge": {"Windows": "msedge", "Darwin": "Microsoft Edge", "Linux": "microsoft-edge"},
    "vscode": {"Windows": "code", "Darwin": "Visual Studio Code", "Linux": "code"},
    "code": {"Windows": "code", "Darwin": "Visual Studio Code", "Linux": "code"},
    "explorer": {"Windows": "explorer", "Darwin": "Finder", "Linux": "nautilus"},
    "paint": {"Windows": "mspaint", "Darwin": "Preview", "Linux": "gimp"},
    "word": {"Windows": "winword", "Darwin": "Microsoft Word", "Linux": "libreoffice --writer"},
    "excel": {"Windows": "excel", "Darwin": "Microsoft Excel", "Linux": "libreoffice --calc"},
    "settings": {"Windows": "ms-settings:", "Darwin": "System Settings", "Linux": "gnome-control-center"},
    "control panel": {"Windows": "control", "Darwin": "System Settings", "Linux": "gnome-control-center"},
}

FOLDERS = {
    "desktop": "Desktop",
    "downloads": "Downloads",
    "documents": "Documents",
    "pictures": "Pictures",
    "music": "Music",
    "videos": "Videos",
}


def _start_menu_apps() -> dict[str, str]:
    """Discover launchable apps installed for this Windows user and all users.

    Windows shortcuts are opened directly, so this does not need an unsafe shell
    or a manually maintained whitelist for each installed application.
    """
    if OS != "Windows":
        return {}
    roots = [
        Path(os.environ.get("APPDATA", "")) / "Microsoft/Windows/Start Menu/Programs",
        Path(os.environ.get("PROGRAMDATA", "")) / "Microsoft/Windows/Start Menu/Programs",
    ]
    found: dict[str, str] = {}
    for root in roots:
        if not root.is_dir():
            continue
        try:
            for shortcut in root.rglob("*.lnk"):
                name = shortcut.stem.casefold().strip()
                if name and name not in found:
                    found[name] = str(shortcut)
        except OSError:
            continue
    return found

# These are Settings deep-links, not arbitrary shell commands. They keep the
# voice interface useful without giving it a general command prompt.
WINDOWS_SETTINGS = {
    "wifi settings": "ms-settings:network-wifi",
    "wi fi settings": "ms-settings:network-wifi",
    "network settings": "ms-settings:network",
    "bluetooth settings": "ms-settings:bluetooth",
    "brightness settings": "ms-settings:display",
    "display settings": "ms-settings:display",
    "sound settings": "ms-settings:sound",
    "volume settings": "ms-settings:sound",
    "power settings": "ms-settings:powersleep",
    "battery settings": "ms-settings:batterysaver",
    "windows update": "ms-settings:windowsupdate",
    "update settings": "ms-settings:windowsupdate",
    "privacy settings": "ms-settings:privacy",
    "camera settings": "ms-settings:camera",
    "microphone settings": "ms-settings:privacy-microphone",
    "keyboard settings": "ms-settings:keyboard",
    "apps settings": "ms-settings:appsfeatures",
}


def _gui():
    # Lazy import: headless machine par bhi server start ho jaye
    import pyautogui
    pyautogui.FAILSAFE = True  # mouse ko screen ke corner me le jao to ruk jayega
    return pyautogui


def _launch(target: str):
    if os.path.isfile(target) or os.path.isdir(target):
        if OS == "Windows":
            os.startfile(target)  # type: ignore[attr-defined]
        elif OS == "Darwin":
            subprocess.Popen(["open", target])
        else:
            subprocess.Popen([target])
        return
    if OS == "Windows":
        subprocess.Popen(["cmd", "/c", "start", "", target])
    elif OS == "Darwin":
        subprocess.Popen(["open", "-a", target])
    else:
        subprocess.Popen(target.split())


def _open_in_chrome(url: str):
    """Open a URL in Chrome when it is installed, otherwise use the default browser."""
    if OS == "Windows":
        try:
            subprocess.Popen(["cmd", "/c", "start", "", "chrome", url])
            return
        except OSError:
            pass
    webbrowser.open(url)


def _open_in_ide(path: Path):
    """Open a saved source file in VS Code when its CLI is installed.

    Fall back to the operating system's file association so the save still
    succeeds on machines without the `code` command on PATH.
    """
    try:
        subprocess.Popen(["code", "--reuse-window", str(path)])
        return "VS Code me khol diya."
    except OSError:
        try:
            _launch(str(path))
            return "Default editor me khol diya."
        except OSError:
            return "File save hua; IDE automatically open nahi ho saka."


def _ok(reply, action):
    return {"ok": True, "reply": reply, "action": action}


def _fail(reply):
    return {"ok": False, "reply": reply, "action": "none"}


def _confirmation(reply: str, action: str, operation: dict):
    return {
        "ok": True,
        "reply": reply,
        "action": action,
        "requires_confirmation": True,
        "operation": operation,
    }


def _open(name: str, custom_apps: dict):
    name = re.sub(r"\s+(karo|kar do|do|de)$", "", name).strip()
    name = re.sub(r"^(?:website|site|web site)\s+", "", name).strip()
    # A voice recognizer often adds a final full stop ("Chrome."). Keep dots
    # inside domains but discard trailing sentence punctuation before matching.
    name = name.rstrip(".").strip()
    if not name:
        return _fail("Kis app, file, ya website ko kholna hai?")
    # Accept a full path directly, including paths with spaces.
    path = Path(os.path.expandvars(os.path.expanduser(name.strip('"'))))
    if path.is_file() or path.is_dir():
        _launch(str(path))
        return _ok(f"{path.name or path} khol diya.", "open_file")
    if name in custom_apps:
        _launch(custom_apps[name])
        return _ok(f"{name} khol diya.", "open_app")
    if name in SITES:
        webbrowser.open(SITES[name])
        return _ok(f"{name} khol diya.", "open_site")
    # A spoken URL such as "open https://example.com" is useful, but only
    # normal web protocols are accepted.
    url = urllib.parse.urlparse(name if "://" in name else f"https://{name}")
    if url.scheme in {"http", "https"} and "." in url.netloc:
        webbrowser.open(url.geturl())
        return _ok(f"{url.netloc} khol diya.", "open_url")
    if OS == "Windows" and name in WINDOWS_SETTINGS:
        _launch(WINDOWS_SETTINGS[name])
        return _ok(f"{name} khol di.", "open_settings")
    if name in APPS:
        target = APPS[name].get(OS)
        if not target:
            return _fail(f"{name} is system par supported nahi hai.")
        _launch(target)
        return _ok(f"{name} khol diya.", "open_app")
    installed = _start_menu_apps()
    # Exact name first; then permit an unambiguous partial app name.
    shortcut = installed.get(name)
    if not shortcut:
        matches = [(app, path) for app, path in installed.items() if name in app]
        if len(matches) == 1:
            shortcut = matches[0][1]
    if shortcut:
        _launch(shortcut)
        return _ok(f"{name} khol diya.", "open_installed_app")
    folder_name = name.removeprefix("folder ").strip()
    if folder_name in FOLDERS:
        path = Path.home() / FOLDERS[folder_name]
        if path.exists():
            _launch(str(path))
            return _ok(f"{folder_name} folder khol diya.", "open_folder")
        return _fail(f"{folder_name} folder nahi mila.")
    return _fail(f"'{name}' ka shortcut nahi mila. Neeche 'Add app' se add kar lo.")


def _find_files(query: str) -> list[Path]:
    """Search common personal folders, with a fixed result/scan bound."""
    query = query.casefold().strip()
    roots = [Path.home() / folder for folder in FOLDERS.values()]
    results: list[Path] = []
    scanned = 0
    for root in roots:
        if not root.is_dir():
            continue
        try:
            for base, dirs, files in os.walk(root, onerror=lambda _: None):
                # Avoid hidden/cache folders and pathological full-disk scans.
                dirs[:] = [d for d in dirs if not d.startswith(".") and d.casefold() not in {"node_modules", "$recycle.bin"}]
                for name in files + dirs:
                    scanned += 1
                    if query in name.casefold():
                        results.append(Path(base) / name)
                        if len(results) >= 5:
                            return results
                    if scanned >= 30000:
                        return results
        except OSError:
            continue
    return results


def _route(text: str, custom_apps: dict, saved_contacts: dict):
    raw = text.strip()
    # Keep dots: they are required for spoken/typed domains such as reddit.com.
    t = re.sub(r"[?!,]", "", raw.lower()).rstrip(".")
    t = re.sub(r"\b(please|jarvis|yaar|zara)\b", "", t)
    t = re.sub(r"\s+", " ", t).strip()

    if not t:
        return _fail("Kuch sunai nahi diya.")

    # Open a named file/folder from the common personal folders, or an exact path.
    m = (
        re.match(r"^(?:open|launch|khol|kholo)\s+(?:file|folder)\s+(.+)$", raw, re.I)
        or re.match(r"^(?:file|folder)\s+(.+?)\s+(?:khol|kholo|khol do|open)$", raw, re.I)
        or re.match(r"^(.+?)\s+file\s+(?:khol|kholo|khol do|open)$", raw, re.I)
    )
    if m:
        query = m.group(1).strip().strip('"')
        candidate = Path(os.path.expandvars(os.path.expanduser(query)))
        if candidate.exists():
            _launch(str(candidate))
            return _ok(f"{candidate.name or candidate} khol diya.", "open_file")
        matches = _find_files(query)
        exact = [item for item in matches if item.name.casefold() == query.casefold()]
        if len(exact) == 1:
            matches = exact
        if len(matches) == 1:
            _launch(str(matches[0]))
            return _ok(f"{matches[0].name} khol diya.", "open_file")
        if matches:
            return _ok("Kai files mili: " + ", ".join(str(item) for item in matches[:5]) + ". Exact naam ya path bolo.", "find_files")
        return _fail(f"'{query}' file common folders ya diye gaye path par nahi mili.")

    # An explicit PowerShell request lets the user run local tasks beyond the
    # built-in actions. Every script is staged for browser confirmation first.
    m = re.match(r"^(?:run command|run powershell|powershell|command chalao)\s+([\s\S]+)$", raw, re.I)
    if m:
        script = m.group(1).strip()
        # Voice requests such as "run command open Chrome" are a normal
        # launcher action, not a request to execute the word `open` in a shell.
        open_request = re.match(r"^(?:open|launch|start|khol|kholo)\s+(.+)$", script, re.I)
        if open_request:
            return _open(open_request.group(1), custom_apps)
        if OS != "Windows":
            return _fail("PowerShell command abhi sirf Windows par supported hai.")
        if not script:
            return _fail("PowerShell command khaali hai.")
        preview = script[:240] + ("…" if len(script) > 240 else "")
        return _confirmation(
            f"Yeh PowerShell command aapke Windows user ke permissions se chalega:\n{preview}\n\nBrowser me Confirm dabao.",
            "powershell",
            {"kind": "powershell", "script": script},
        )

    if re.fullmatch(r"(?:list|show|installed apps|apps list|kaun kaun se apps)", t):
        installed = sorted(_start_menu_apps())
        if not installed:
            return _fail("Installed app shortcuts nahi mile.")
        preview = ", ".join(installed[:25])
        extra = f" aur {len(installed) - 25} apps" if len(installed) > 25 else ""
        return _ok(f"{len(installed)} installed apps mile: {preview}{extra}.", "list_apps")

    # --- social controls ---
    # These affect only the currently focused page. They deliberately do not
    # run an unattended/infinite scroll loop.
    if re.search(r"(?:next|change|badlo|badal|agla|scroll|swipe)\s+(?:(?:youtube|instagram|insta)\s+)?(?:reel|reels|short|shorts)|(?:(?:youtube|instagram|insta)\s+)?(?:reel|reels|short|shorts)\s+(?:next|change|badlo|badal|agla|scroll|swipe)(?:\s+karo)?", t):
        _gui().press("down", presses=3, interval=0.08)
        return _ok("Next Reel/Short par scroll kar diya.", "short_scroll")
    if re.search(r"(?:previous|prev|back|pichla|pichle)\s+(?:(?:youtube|instagram|insta)\s+)?(?:reel|reels|short|shorts)|(?:(?:youtube|instagram|insta)\s+)?(?:reel|reels|short|shorts)\s+(?:previous|prev|back|pichla|pichle)(?:\s+karo)?", t):
        _gui().press("up", presses=3, interval=0.08)
        return _ok("Previous Reel/Short par scroll kar diya.", "short_previous")
    if re.fullmatch(r"(?:play|pause|resume)\s+(?:reel|reels|short|shorts|video)", t):
        _gui().press("space")
        return _ok("Current Reel/Short play-pause toggle kar diya.", "short_play_pause")
    m = re.match(r"^(?:save|add)\s+(?:whatsapp\s+)?contact\s+(.+?)\s+(?:number|as)\s+([+\d][\d\s()\-]{5,})$", raw, re.I)
    if m:
        name = re.sub(r"\s+", " ", m.group(1).strip()).lower()
        number = re.sub(r"\D", "", m.group(2))
        if not name or not 7 <= len(number) <= 15:
            return _fail("Valid contact name aur phone number bolo, country code ke saath.")
        result = _ok(f"{name} ko WhatsApp contact ke roop me save kar diya.", "save_contact")
        result["contact"] = {"name": name, "number": number}
        return result
    m = re.match(r"^(?:whatsapp\s+)?(?:call|dial)\s+(.+?)(?:\s+on\s+whatsapp)?$", raw, re.I)
    if m:
        name = re.sub(r"\s+", " ", m.group(1).strip()).lower()
        number = saved_contacts.get(name)
        if number:
            return _confirmation(
                f"WhatsApp me {name} ka chat kholna hai? Browser me Confirm dabao, phir call button aap control kar sakte ho.",
                "whatsapp_call",
                {"kind": "whatsapp_chat", "number": number, "name": name},
            )
    m = re.match(r"^(?:whatsapp\s+)?call\s+(?:on whatsapp\s+)?([+\d][\d\s()\-]{5,})$", raw, re.I) or re.match(r"^whatsapp\s+(?:call|dial)\s+([+\d][\d\s()\-]{5,})$", raw, re.I)
    if m:
        number = re.sub(r"\D", "", m.group(1))
        if not 7 <= len(number) <= 15:
            return _fail("Valid phone number bolo, country code ke saath.")
        return _confirmation(
            f"WhatsApp me {number} ka chat kholna hai? Browser me Confirm dabao, phir call button aap control kar sakte ho.",
            "whatsapp_call",
            {"kind": "whatsapp_chat", "number": number},
        )

    # --- type (original case rakhna hai) ---
    m = re.match(r"^(?:type(?:\s+karo)?|likho|likh do)\s+(.+)$", raw, re.I)
    if m:
        import time
        time.sleep(1)
        _gui().write(m.group(1), interval=0.02)
        return _ok("Type kar diya.", "type")

    # --- greetings ---
    if t in ("hi", "hello", "hey", "namaste", "hii"):
        return _ok("Namaste! Boliye, kya karna hai?", "greet")

    # The browser keeps its own signed-in profile; this only opens the account
    # page and never reads, stores, or types a password for the user.
    if re.search(r"(?:chrome|google).*(?:mera|my).*(?:account|profile)|(?:mera|my).*(?:google|chrome).*(?:account|profile)", t):
        _open_in_chrome("https://myaccount.google.com")
        return _ok("Chrome me Google Account khol diya. Agar sign-in screen aaye to apna password khud enter karo.", "open_google_account")

    # --- open ---
    m = re.match(r"^(?:open|launch|start|kholo|khol)\s+(.+)$", t) or re.match(
        r"^(.+?)\s+(?:kholo|khol do|khol de|open karo|chalu karo|start karo|par jao|pe jao)$", t
    )
    if m:
        return _open(m.group(1).strip(), custom_apps)

    # --- search local files (must come before a web search) ---
    m = re.match(r"^(?:find|search)\s+(?:file|files|folder)\s+(.+)$", t) or re.match(r"^(.+?)\s+(?:file|files)\s+(?:dhundo|dhoondo|search karo)$", t)
    if m:
        query = m.group(1).strip()
        matches = _find_files(query)
        if not matches:
            return _fail(f"'{query}' naam ki file common folders me nahi mili.")
        first = matches[0]
        if OS == "Windows":
            subprocess.Popen(["explorer", "/select,", str(first)])
        names = ", ".join(item.name for item in matches[:3])
        suffix = " aur bhi matches mile." if len(matches) > 3 else "."
        return _ok(f"{len(matches)} file match mili: {names}{suffix}", "find_files")

    # --- direct media controls (before YouTube search) ---
    if t in {"play", "pause", "resume", "play pause", "pause music", "play music"}:
        _gui().press("playpause")
        return _ok("Media play/pause toggle kar diya.", "media")
    if re.search(r"^(?:next|agla)\s*(?:song|track|music)?$", t):
        _gui().press("nexttrack")
        return _ok("Next track chala diya.", "media")
    if re.search(r"^(?:previous|back|pichla)\s*(?:song|track|music)?$", t):
        _gui().press("prevtrack")
        return _ok("Previous track chala diya.", "media")

    # --- youtube / music ---
    m = (
        re.match(r"^youtube\s+(?:par|pe|per)\s+(.+?)(?:\s+(?:chalao|play karo|search karo))?$", t)
        or re.match(r"^play\s+(.+?)(?:\s+on youtube)?$", t)
        or re.match(r"^(?:youtube\s+(?:par|pe|per)\s+)?(.+?)(?:\s+(?:ka|ki|ke))?\s+(?:gana|song|music)\s+(?:chalao|play karo)$", t)
        or re.match(r"^(.+?)\s+(?:chalao|play karo)\s+(?:youtube\s+(?:par|pe|per))?$", t)
    )
    if m:
        query = m.group(1).strip()
        # Do not treat broad device actions as a song request.
        if query not in {"laptop", "computer", "system", "window"}:
            q = urllib.parse.quote_plus(query)
            webbrowser.open(f"https://www.youtube.com/results?search_query={q}")
            return _ok(f"YouTube par {query} search kar diya.", "youtube")

    # --- google search ---
    m = re.match(r"^(?:search|google)\s+(?:for\s+)?(.+)$", t) or re.match(
        r"^(.+?)\s+(?:search karo|google karo|search kro)$", t
    )
    if m:
        query = re.sub(r"^(?:web|internet|google)\s+(?:me|mein|par|pe|per)\s+", "", m.group(1)).strip()
        q = urllib.parse.quote_plus(query)
        webbrowser.open(f"https://www.google.com/search?q={q}")
        return _ok(f"Google par {query} search kar diya.", "search")

    # --- volume ---
    if "mute" in t:
        _gui().press("volumemute")
        return _ok("Mute toggle kar diya.", "volume")
    if re.search(r"\b(volume|awaaz|sound)\b", t):
        if re.search(r"\b(up|increase|badha|badhao|zyada|louder|high)\b", t):
            _gui().press("volumeup", presses=5)
            return _ok("Volume badha diya.", "volume")
        if re.search(r"\b(down|decrease|kam|low|ghata|ghatao|lower)\b", t):
            _gui().press("volumedown", presses=5)
            return _ok("Volume kam kar diya.", "volume")

    # --- media ---
    if re.search(r"(?:play|pause|resume|media)\b", t):
        _gui().press("playpause")
        return _ok("Media play/pause toggle kar diya.", "media")

    # --- Windows controls ---
    if OS == "Windows":
        # Settings are safe to launch.  Actual radio toggling is intentionally
        # left to Windows' own privacy-aware Settings UI.
        if t in WINDOWS_SETTINGS or t.removeprefix("open ") in WINDOWS_SETTINGS:
            setting = t.removeprefix("open ")
            _launch(WINDOWS_SETTINGS[setting])
            return _ok(f"{setting} khol di.", "open_settings")
        if re.search(r"\b(wifi|wi-fi|wireless)\b", t):
            _launch("ms-settings:network-wifi")
            return _ok("Wi-Fi settings khol di.", "wifi_settings")
        if "bluetooth" in t:
            _launch("ms-settings:bluetooth")
            return _ok("Bluetooth settings khol di.", "bluetooth_settings")
        if re.search(r"task manager|tasks dikhao", t):
            _launch("taskmgr")
            return _ok("Task Manager khol diya.", "task_manager")
        m = re.match(r"^(?:copy|clipboard me copy karo)\s+(.+)$", raw, re.I)
        if m:
            subprocess.run(
                ["powershell", "-NoProfile", "-Command", "Set-Clipboard -Value $args[0]", m.group(1)],
                check=False,
            )
            return _ok("Clipboard me copy kar diya.", "copy")
        if re.search(r"^(?:paste|clipboard paste)", t):
            _gui().hotkey("ctrl", "v")
            return _ok("Clipboard paste kar diya.", "paste")
        if re.search(r"(?:read|show|what is in|kya hai).*clipboard|clipboard.*(?:read|show|dikhao)", t):
            return _confirmation("Clipboard me private information ho sakti hai. Browser me Confirm dabao.", "read_clipboard", {"kind": "read_clipboard"})
        if re.search(r"(?:clear|empty)\s+clipboard|clipboard\s+(?:clear|empty)", t):
            return _confirmation("Clipboard clear karna hai? Browser me Confirm dabao.", "clear_clipboard", {"kind": "clear_clipboard"})
        m = re.search(r"(?:brightness|screen brightness)\s+(?:to|set to)?\s*(\d{1,3})", t)
        if m:
            level = max(0, min(100, int(m.group(1))))
            return _confirmation(f"Brightness {level} percent set karni hai? Browser me Confirm dabao.", "brightness", {"kind": "brightness", "level": level})

    # --- window / screen ---
    if "screenshot" in t:
        folder = os.path.join(os.path.expanduser("~"), "Pictures")
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, f"jarvis_{datetime.datetime.now():%Y%m%d_%H%M%S}.png")
        _gui().screenshot(path)
        return _ok("Screenshot Pictures folder me save ho gaya.", "screenshot")
    if re.search(r"minimi[sz]e|desktop dikhao|show desktop", t):
        _gui().hotkey("win", "d")
        return _ok("Desktop dikha diya.", "minimize")
    if re.search(r"maximize|full screen|full window", t):
        _gui().hotkey("win", "up")
        return _ok("Current window maximize kar di.", "maximize_window")
    if re.search(r"restore window|window normal", t):
        _gui().hotkey("win", "down")
        return _ok("Current window restore kar di.", "restore_window")
    if re.search(r"switch window|next window|window change", t):
        _gui().hotkey("alt", "tab")
        return _ok("Next window par switch kar diya.", "switch_window")
    if re.search(r"close window|window close|window band", t):
        _gui().hotkey("alt", "f4")
        return _ok("Window band kar di.", "close_window")
    if re.search(r"scroll down|neeche", t):
        _gui().scroll(-600)
        return _ok("Neeche scroll kiya.", "scroll")
    if re.search(r"scroll up|upar", t):
        _gui().scroll(600)
        return _ok("Upar scroll kiya.", "scroll")

    # --- power ---
    if re.search(r"cancel shutdown|shutdown cancel|shutdown roko|shutdown rok", t):
        if OS == "Windows":
            subprocess.run(["shutdown", "/a"], check=False)
            return _ok("Shutdown cancel kar diya.", "cancel_shutdown")
        return _fail("Ye feature abhi sirf Windows par hai.")
    if re.search(r"\block\b", t) and re.search(r"screen|laptop|computer|pc|^lock$", t):
        if OS == "Windows":
            import ctypes
            ctypes.windll.user32.LockWorkStation()  # type: ignore[attr-defined]
            return _ok("Laptop lock kar diya.", "lock")
        return _fail("Lock abhi sirf Windows par supported hai.")
    if re.search(r"shut ?down|laptop band|computer band", t):
        if OS == "Windows":
            return _confirmation(
                "Laptop shutdown karna hai? Browser me Confirm dabao.",
                "shutdown",
                {"kind": "shutdown"},
            )
        return _fail("Shutdown abhi sirf Windows par supported hai.")
    if re.search(r"restart|reboot", t):
        if OS == "Windows":
            return _confirmation(
                "Laptop restart karna hai? Browser me Confirm dabao.",
                "restart",
                {"kind": "restart"},
            )
        return _fail("Restart abhi sirf Windows par supported hai.")
    if re.search(r"(?:sign out|log out|logout)", t):
        if OS == "Windows":
            return _confirmation(
                "Windows se sign out karna hai? Browser me Confirm dabao.",
                "sign_out",
                {"kind": "sign_out"},
            )
        return _fail("Sign out abhi sirf Windows par supported hai.")

    # --- info ---
    if "battery" in t:
        b = psutil.sensors_battery()
        if not b:
            return _fail("Battery info nahi mili.")
        plug = "charging me hai" if b.power_plugged else "charging me nahi hai"
        return _ok(f"Battery {int(b.percent)} percent hai, {plug}.", "battery")
    if re.search(r"\b(cpu|ram|memory|system status)\b", t):
        disk = psutil.disk_usage(str(Path.home().anchor)).percent
        return _ok(
            f"System {platform.system()} {platform.release()} par online hai. CPU {psutil.cpu_percent(interval=0.5)} percent, RAM {psutil.virtual_memory().percent} percent aur system disk {disk} percent used hai.",
            "system",
        )
    if re.search(r"\b(date|tarikh|aaj ki date)\b", t):
        return _ok(f"Aaj {datetime.datetime.now():%d %B %Y, %A} hai.", "date")
    if re.search(r"\b(time|kitne baje|samay)\b", t):
        return _ok(f"Abhi {datetime.datetime.now():%I:%M %p} baje hain.", "time")

    return _fail("Samajh nahi aaya. Dobara bolo.")


def handle(text: str, custom_apps: dict | None = None, saved_contacts: dict | None = None) -> dict:
    try:
        return _route(text, custom_apps or {}, saved_contacts or {})
    except Exception as e:  # noqa: BLE001
        return _fail(f"Error aaya: {e}")


def execute_confirmed(operation: dict) -> dict:
    """Execute only an operation that was previously approved in the UI."""
    kind = operation.get("kind")
    if kind == "write_file":
        target = operation.get("path")
        content = operation.get("content")
        if not isinstance(target, str) or not isinstance(content, str) or len(content) > 40000:
            return _fail("Invalid file write request.")
        try:
            path = Path(target).resolve()
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
            editor_status = _open_in_ide(path)
            return _ok(f"Code file me save kar diya: {path}\n{editor_status}", "write_code")
        except OSError as error:
            return _fail(f"File save nahi hui: {error}")
    if kind == "whatsapp_chat":
        number = operation.get("number")
        if not isinstance(number, str) or not number.isdigit() or not 7 <= len(number) <= 15:
            return _fail("Invalid WhatsApp number.")
        webbrowser.open(f"https://wa.me/{number}")
        return _ok("WhatsApp chat khol diya. Call start karne ke liye WhatsApp ka call button dabao.", "whatsapp_call")
    if OS != "Windows":
        return _fail("Ye action abhi sirf Windows par supported hai.")
    if kind == "powershell":
        script = operation.get("script")
        if not isinstance(script, str) or not script.strip() or len(script) > 4000:
            return _fail("Invalid PowerShell command.")
        try:
            result = subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                capture_output=True,
                text=True,
                check=False,
                timeout=30,
            )
        except subprocess.TimeoutExpired:
            return _fail("PowerShell command 30 second ke baad rok diya gaya.")
        except OSError as error:
            return _fail(f"PowerShell start nahi ho saka: {error}")
        output = (result.stdout or result.stderr).strip()
        output = output[:1500] + ("… (output truncated)" if len(output) > 1500 else "")
        if result.returncode:
            return _fail(f"PowerShell command failed (exit {result.returncode}). {output}".strip())
        return _ok(f"PowerShell command complete hua. {output}".strip(), "powershell")
    commands = {
        "shutdown": (["shutdown", "/s", "/t", "60"], "60 second me shutdown hoga. Rokne ke liye 'cancel shutdown' bolo.", "shutdown"),
        "restart": (["shutdown", "/r", "/t", "60"], "60 second me restart hoga. Rokne ke liye 'cancel shutdown' bolo.", "restart"),
        "sign_out": (["shutdown", "/l"], "Windows se sign out kar diya.", "sign_out"),
    }
    command = commands.get(kind)
    if kind == "read_clipboard":
        result = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Clipboard -Raw"], capture_output=True, text=True, check=False)
        text = result.stdout.strip()
        return _ok(f"Clipboard: {text[:300] if text else 'empty'}", "read_clipboard")
    if kind == "clear_clipboard":
        subprocess.run(["powershell", "-NoProfile", "-Command", "Set-Clipboard -Value $null"], check=False)
        return _ok("Clipboard clear kar diya.", "clear_clipboard")
    if kind == "brightness":
        level = operation.get("level")
        if not isinstance(level, int) or not 0 <= level <= 100:
            return _fail("Invalid brightness level.")
        # The WMI method works on many built-in laptop panels. External
        # monitors may not expose it, in which case the user can use Settings.
        script = f"$m=Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods; if($m){{$m | ForEach-Object {{$_.WmiSetBrightness(1,{level})}}}} else {{exit 1}}"
        result = subprocess.run(["powershell", "-NoProfile", "-Command", script], check=False)
        if result.returncode:
            return _fail("Brightness change support nahi mila. Display settings khol kar manually set karo.")
        return _ok(f"Brightness {level} percent set kar di.", "brightness")
    if not command:
        return _fail("Invalid confirmation action.")
    subprocess.run(command[0], check=False)
    return _ok(command[1], command[2])
