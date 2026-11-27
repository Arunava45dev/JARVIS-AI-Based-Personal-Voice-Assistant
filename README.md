<div align="center">

# 🤖 JARVIS

### Voice-Controlled Laptop Assistant

**Speak. Jarvis listens. Your laptop obeys.** 🎙️⚡

![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)
![Vite](https://img.shields.io/badge/Vite-646CFF?style=for-the-badge&logo=vite&logoColor=white)
![MongoDB](https://img.shields.io/badge/MongoDB_Atlas-47A248?style=for-the-badge&logo=mongodb&logoColor=white)
![OpenAI](https://img.shields.io/badge/OpenAI-412991?style=for-the-badge&logo=openai&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)

![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?style=flat-square&logo=windows&logoColor=white)
![Local Only](https://img.shields.io/badge/Server-127.0.0.1_only-success?style=flat-square)
![Status](https://img.shields.io/badge/Status-Active-brightgreen?style=flat-square)

</div>

---

## ✨ Overview

**Jarvis** is a voice-controlled assistant that runs **locally on your laptop**.

- 🎤 The **frontend** listens to your voice through the browser microphone
- 🧠 **General questions** are answered by AI, ChatGPT-style
- 💻 **Laptop commands** (open apps, take screenshots, check system status, and more) are executed by the local backend
- 🔒 **Safe by design**: sensitive actions always ask for confirmation first

---

## 🏗️ Architecture

```mermaid
flowchart LR
    A[🎙️ Browser Mic<br/>React + Vite] -->|API Key + Text| B[⚙️ FastAPI Backend<br/>127.0.0.1:8000]
    B -->|Laptop command?| C[💻 Local Actions<br/>Apps, Files, Screenshot]
    B -->|General question?| D[🧠 OpenAI API]
    B -.->|Optional| E[(🍃 MongoDB Atlas<br/>History, Contacts, Links)]
```

---

## 🚀 Features

| | Feature | Details |
|---|---|---|
| 🗣️ | **Voice Control** | Listens to commands via the browser microphone |
| 🤖 | **AI Chat** | Natural follow-up conversations, like ChatGPT or Claude |
| 🖥️ | **Installed Apps** | Start Menu shortcuts are auto-discovered: `open Spotify` |
| 📂 | **File Opener** | `open file report.pdf` or give a full path |
| ⌨️ | **Typing** | Types text into the active window |
| 👨‍💻 | **Code Generation** | Generate code → preview → confirm → save → opens in VS Code |
| 🔍 | **Web Search** | `Search for ...` opens Google results in your browser |
| 💬 | **WhatsApp** | Opens a saved contact's chat after confirmation |
| 🗄️ | **History & Contacts** | Stored in MongoDB Atlas (optional) |
| 🛡️ | **Confirmation Layer** | Browser confirmation for every sensitive action |

---

## 📁 Project Structure

```
jarvis/
├── backend/
│   ├── main.py             # FastAPI app
│   ├── commands.py         # Command router (_route)
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── src/
    ├── package.json
    └── .env.example
```

---

## ⚙️ Setup

### 1️⃣ MongoDB Atlas *(optional)*

1. Create a free cluster at [atlas.mongodb.com](https://atlas.mongodb.com)
2. **Database Access** → create a user and password
3. **Network Access** → add your IP address
4. **Connect → Drivers** → copy the connection string

> 💡 `MONGO_URI` is optional. Without it, history, saved contacts, and custom links won't be saved, but AI chat and the built-in laptop controls will still work.

### 2️⃣ Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate          # Windows (Mac/Linux: source venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env         # Mac/Linux: cp .env.example .env
```

Fill in `backend/.env`:

```env
JARVIS_API_KEY=your_jarvis_key_here
OPENAI_API_KEY=your_openai_key_here
OPENAI_MODEL=gpt-4.1-mini
MONGO_URI=your_mongodb_connection_string   # optional
```

> ⚠️ **Never put the AI key in the frontend.** It must stay only in the backend's local `.env`.

Start the server:

```bash
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

✅ Health check: <http://127.0.0.1:8000/api/health>

### 3️⃣ Frontend

```bash
cd frontend
copy .env.example .env         # set VITE_API_KEY to the same key as the backend
npm install
npm run dev
```

🌐 Open <http://localhost:5173> in **Chrome or Edge** and **allow microphone access**.

---

## 🎮 Command Cheat Sheet

| 🗣️ Say / Type | ⚡ What happens |
|---|---|
| `open Chrome` | Launches Chrome |
| `open Spotify` / `open Adobe Acrobat` | Launches the app from Start Menu shortcuts |
| `list installed apps` | Lists all discovered app shortcuts |
| `take screenshot` | Captures a screenshot |
| `system status` | Shows system information |
| `open file report.pdf` | Searches common personal folders and opens the file |
| `open file D:\jarvis\notes.txt` | Opens a file by its full path |
| `type Hello world` | Types the text into the active window |
| `Write code for a Python calculator to D:\jarvis\calculator.py` | Generates code → preview → confirm → save |
| `Search for python tutorials` | Opens Google results in the browser |
| `WhatsApp call <saved contact>` | Opens the WhatsApp chat after confirmation |
| `run command <PowerShell script>` | Runs after confirmation (30s timeout) |
| `cancel shutdown` | Cancels the 60-second shutdown delay |

> 📝 For typing, make sure the window you want to type into is **active** first.

---

## 🛡️ Safety & Security

- 🔐 The server runs only on **`127.0.0.1`**, so it is not accessible from the internet
- 🔑 An **API key is required on every request**
- 🧱 The AI key lives only in the backend's local `.env`
- ✅ **Confirmation required** for PowerShell execution, saving code files, launching WhatsApp chats, and other sensitive actions
- ⏱️ PowerShell commands **time out after 30 seconds** and their output is limited
- 📁 Replacing an existing file also asks for confirmation
- ⏳ Shutdown has a **60-second delay** (say `cancel shutdown` to stop it)
- 📌 Custom apps are added only if their file path actually exists
- 🚫 Jarvis restricts local actions to specific commands, so unreviewed voice transcription or background input can never trigger arbitrary command execution

---

## ⚠️ Limitations

- 🌐 No general-purpose internet browsing, account login, or arbitrary website automation
- 📞 WhatsApp calls must be started manually inside the app. Regular phone calls need a telephony provider and account setup
- 🔔 Windows/WhatsApp Desktop notifications can't be read or forwarded. That would require a separate Windows packaged notification-listener app with the `userNotificationListener` capability and your explicit permission. This bridge isn't included yet
- ✉️ Replies in WhatsApp Desktop remain manual

---

## ➕ Adding a New Command

Add another `if re.search(...)` block inside `_route()` in `backend/commands.py`:

```python
if re.search(r"open notepad", text, re.IGNORECASE):
    # your action here
    return {"reply": "Opening Notepad"}
```

---

## 🧰 Tech Stack

| Layer | Technology |
|---|---|
| 🎨 Frontend | React + Vite, browser speech recognition |
| ⚙️ Backend | Python, FastAPI, Uvicorn |
| 🧠 AI | OpenAI API |
| 🗄️ Database | MongoDB Atlas *(optional)* |
| 💻 OS | Windows (Mac/Linux partial) |

---

## 🤝 Contributing

1. **Fork** the repository
2. Create a branch: `git checkout -b feature/amazing-command`
3. Commit your changes: `git commit -m "Add amazing command"`
4. Push the branch: `git push origin feature/amazing-command`
5. Open a **Pull Request** 🎉

---

## 📜 License

This project is licensed under the [MIT License](LICENSE).

---

<div align="center">

**Made with ❤️ and ☕ by [Arunava Chatterjee](https://github.com/your-username)**

⭐ If you like this project, give the repo a **star**!

</div>
