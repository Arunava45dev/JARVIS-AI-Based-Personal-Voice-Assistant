# Jarvis – Voice Control (FastAPI + React + MongoDB Atlas)

Backend aapke LAPTOP par chalta hai (wahi actions karta hai). Frontend browser me mic se sunta hai.
Normal questions ka answer AI deta hai; laptop commands local backend chalata hai.

## 1) MongoDB Atlas
1. atlas.mongodb.com par free cluster banao
2. Database Access -> user + password banao
3. Network Access -> apna IP add karo
4. Connect -> Drivers -> connection string copy karo

## 2) Backend
```
cd backend
python -m venv venv
venv\Scripts\activate          # Windows  (Mac/Linux: source venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env         # Mac/Linux: cp .env.example .env
# .env me JARVIS_API_KEY aur OPENAI_API_KEY bharo
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```
Check: http://127.0.0.1:8000/api/health

`MONGO_URI` optional hai. Iske bina history, saved contacts aur custom links
save nahi honge, lekin AI chat aur built-in laptop controls chalenge.

## AI chat setup
`backend/.env` me yeh add karo (frontend me kabhi AI key mat daalna):
```
OPENAI_API_KEY=your_key_here
OPENAI_MODEL=gpt-4.1-mini
```
Ab normal questions aur follow-up conversation ka answer ChatGPT/Claude ki
tarah milega. `open Chrome`, `take screenshot`, aur `system status` jaise
commands pehle laptop par local route hote hain.

## Installed apps
Windows Start Menu ke app shortcuts automatic discover hote hain. `open Spotify`
ya `open Adobe Acrobat` bolo/type karo; manual path add karna zaroori nahi hai.
`list installed apps` se available shortcuts ki list milti hai.

## Files, typing, and code
- `open file report.pdf` ya `report.pdf file kholo` common personal folders me file dhoondhkar kholta hai. Full path, jaise `open file D:\\jarvis\\notes.txt`, bhi de sakte ho.
- `type karo Hello world` active window me text type karta hai. Pehle jis app me likhna hai us window ko active rakho.
- `Write code for a Python calculator to D:\\jarvis\\calculator.py` code generate karke preview aur save confirmation dikhata hai. `backend/.env` me `OPENAI_API_KEY` zaroori hai. Existing file replace hone se pehle bhi confirmation aati hai.
- Confirm karne ke baad saved code VS Code me khulta hai, agar `code` command PATH me ho; warna system ka default editor use hota hai.

## Internet, calling, and WhatsApp
- `Search for ...` Google results browser me kholta hai. Jarvis ko general-purpose internet browsing, account login, ya arbitrary website automation access nahi hai.
- `WhatsApp call <saved contact>` confirmation ke baad WhatsApp chat kholta hai; call ko app me manually start karein. Normal phone calls ke liye telephony provider aur account setup chahiye.
- Windows/WhatsApp Desktop may show its own notifications, but Jarvis cannot currently read or forward them. A separate Windows packaged notification-listener app with the `userNotificationListener` capability and your explicit Windows permission is required; this bridge is not included yet. Replies remain manual in WhatsApp Desktop.

Jarvis local computer actions ko specific commands tak rakhta hai. PowerShell execution, code file saves, WhatsApp chat launch, and other sensitive actions show a confirmation first. Isse kisi unreviewed voice transcription ya background input ke chalte arbitrary command execute hone se bachaya jata hai.

## 3) Frontend
```
cd frontend
copy .env.example .env         # VITE_API_KEY = backend wali same key
npm install
npm run dev
```
Chrome ya Edge me http://localhost:5173 kholo, mic permission allow karo.

## Safety
- Server sirf 127.0.0.1 par chalta hai (internet se access nahi)
- Har request par API key lagti hai
- AI key sirf backend ke local `.env` me rehti hai
- Installed apps Start Menu shortcuts se launch hote hain. Explicit `run command <PowerShell script>` request par Windows command logged-in user ke permissions se chalta hai, lekin har baar browser confirmation zaroori hai; command 30 seconds par timeout hota hai aur output limited hai. Generated file content save karne se pehle preview/confirmation milta hai.
- Shutdown me 60 sec ka delay hai ("cancel shutdown" se ruk jata hai)
- Custom apps sirf wahi add hote hain jinka file path actually exist karta ho

## Naya command add karna
`backend/commands.py` me `_route()` ke andar ek aur `if re.search(...)` block add karo.
