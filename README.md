<div align="center">

# 🤖 JARVIS

### Voice-Controlled Laptop Assistant

**Bolo. Jarvis sunega. Laptop karega.** 🎙️⚡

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

**Jarvis** ek voice-controlled assistant hai jo aapke **laptop par locally** chalta hai.

- 🎤 **Frontend** browser ke mic se aapki awaaz sunta hai
- 🧠 **Normal questions** ka jawab AI deta hai (ChatGPT-style)
- 💻 **Laptop commands** (apps kholna, screenshot, system status, etc.) local backend khud execute karta hai
- 🔒 **Safe by design** — sensitive actions se pehle hamesha confirmation

---

## 🏗️ Architecture

```mermaid
flowchart LR
    A[🎙️ Browser Mic<br/>React + Vite] -->|API Key + Text| B[⚙️ FastAPI Backend<br/>127.0.0.1:8000]
    B -->|Laptop command?| C[💻 Local Actions<br/>Apps, Files, Screenshot]
    B -->|Normal question?| D[🧠 OpenAI API]
    B -.->|Optional| E[(🍃 MongoDB Atlas<br/>History, Contacts, Links)]
```

---

## 🚀 Features

| | Feature | Details |
|---|---|---|
| 🗣️ | **Voice Control** | Browser mic se commands sunta hai |
| 🤖 | **AI Chat** | Follow-up conversation ke saath, ChatGPT/Claude jaisa |
| 🖥️ | **Installed Apps** | Start Menu shortcuts auto-discover — `open Spotify` |
| 📂 | **File Opener** | `open file report.pdf` ya full path de do |
| ⌨️ | **Typing** | Active window me text type karta hai |
| 👨‍💻 | **Code Generation** | Code banao → preview → confirm → save → VS Code me open |
| 🔍 | **Web Search** | `Search for ...` Google results browser me kholta hai |
| 💬 | **WhatsApp** | Saved contact ka chat confirmation ke baad khulta hai |
| 🗄️ | **History & Contacts** | MongoDB Atlas me save (optional) |
| 🛡️ | **Confirmation Layer** | Sensitive actions par browser confirmation |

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

1. [atlas.mongodb.com](https://atlas.mongodb.com) par free cluster banao
2. **Database Access** → user + password banao
3. **Network Access** → apna IP add karo
4. **Connect → Drivers** → connection string copy karo

> 💡 `MONGO_URI` optional hai. Iske bina history, saved contacts aur custom links save nahi honge, lekin AI chat aur built-in laptop controls chalenge.

### 2️⃣ Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate          # Windows (Mac/Linux: source venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env         # Mac/Linux: cp .env.example .env
```

`backend/.env` me ye bharo:

```env
JARVIS_API_KEY=your_jarvis_key_here
OPENAI_API_KEY=your_openai_key_here
OPENAI_MODEL=gpt-4.1-mini
MONGO_URI=your_mongodb_connection_string   # optional
```

> ⚠️ **AI key kabhi frontend me mat daalna.** Wo sirf backend ke local `.env` me rahegi.

Server start karo:

```bash
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

✅ Health check: <http://127.0.0.1:8000/api/health>

### 3️⃣ Frontend

```bash
cd frontend
copy .env.example .env         # VITE_API_KEY = backend wali same key
npm install
npm run dev
```

🌐 **Chrome ya Edge** me <http://localhost:5173> kholo aur **mic permission allow** karo.

---

## 🎮 Commands Cheat Sheet

| 🗣️ Bolo / Type karo | ⚡ Kya hoga |
|---|---|
| `open Chrome` | Chrome launch hoga |
| `open Spotify` / `open Adobe Acrobat` | Start Menu se app khulega |
| `list installed apps` | Available shortcuts ki list |
| `take screenshot` | Screenshot capture |
| `system status` | System ki info |
| `open file report.pdf` | Personal folders me file dhoondh kar kholega |
| `open file D:\jarvis\notes.txt` | Full path se file khulegi |
| `type karo Hello world` | Active window me text type hoga |
| `Write code for a Python calculator to D:\jarvis\calculator.py` | Code → preview → confirm → save |
| `Search for python tutorials` | Google results browser me |
| `WhatsApp call <saved contact>` | Confirmation ke baad WhatsApp chat khulega |
| `run command <PowerShell script>` | Confirmation ke baad execute (30s timeout) |
| `cancel shutdown` | 60 sec shutdown delay cancel |

> 📝 Jis app me type karwana hai, pehle us window ko **active** rakho.

---

## 🛡️ Safety & Security

- 🔐 Server sirf **`127.0.0.1`** par chalta hai — internet se access nahi
- 🔑 **Har request** par API key lagti hai
- 🧱 AI key sirf backend ke local `.env` me rehti hai
- ✅ **Confirmation required**: PowerShell run, code file save, WhatsApp chat launch aur baaki sensitive actions
- ⏱️ PowerShell commands **30 seconds** par timeout hote hain, output limited hai
- 📁 Existing file replace hone se pehle bhi confirmation aati hai
- ⏳ Shutdown me **60 sec delay** hai (`cancel shutdown` se ruk jata hai)
- 📌 Custom apps sirf wahi add hote hain jinka file path actually exist karta ho
- 🚫 Jarvis local actions ko **specific commands** tak limit rakhta hai, taaki unreviewed voice transcription se arbitrary command execute na ho

---

## ⚠️ Limitations

- 🌐 General-purpose internet browsing, account login ya arbitrary website automation **nahi** hai
- 📞 WhatsApp call manually app me start karni hogi. Normal phone calls ke liye telephony provider chahiye
- 🔔 WhatsApp/Windows notifications read ya forward nahi hote. Iske liye alag Windows notification-listener app (`userNotificationListener` capability + explicit permission) chahiye. Ye bridge abhi included nahi hai
- ✉️ Replies manual hi hain WhatsApp Desktop me

---

## ➕ Naya Command Add Karna

`backend/commands.py` me `_route()` ke andar ek aur `if re.search(...)` block add karo:

```python
if re.search(r"open notepad", text, re.IGNORECASE):
    # apna action yahan likho
    return {"reply": "Notepad khol raha hu"}
```

---

## 🧰 Tech Stack

| Layer | Technology |
|---|---|
| 🎨 Frontend | React + Vite, Web Speech (browser mic) |
| ⚙️ Backend | Python, FastAPI, Uvicorn |
| 🧠 AI | OpenAI API |
| 🗄️ Database | MongoDB Atlas *(optional)* |
| 💻 OS | Windows (Mac/Linux partial) |

---

## 🤝 Contributing

1. Repo ko **Fork** karo
2. Branch banao: `git checkout -b feature/amazing-command`
3. Commit karo: `git commit -m "Add amazing command"`
4. Push karo: `git push origin feature/amazing-command`
5. **Pull Request** open karo 🎉

---

## 📜 License

Ye project [MIT License](LICENSE) ke under hai.

---

<div align="center">

**Made with ❤️ and ☕ by [Arunava Chatterjee](https://github.com/your-username)**

⭐ Agar pasand aaya to repo ko **star** zaroor karo!

</div>
