import { useCallback, useEffect, useRef, useState } from "react";

const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";
const KEY = import.meta.env.VITE_API_KEY || "";
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
const headers = { "Content-Type": "application/json", "x-api-key": KEY };
const bars = Array.from({ length: 40 }, (_, i) => i);

function preferredJarvisVoice(voices) {
  const preferred = /microsoft guy|microsoft ryan|microsoft david|google uk english male|google us english|mark|guy|david|george|male/i;
  const english = voices.filter((voice) => /^en(-|_)/i.test(voice.lang));
  return english.find((voice) => preferred.test(voice.name)) || english.find((voice) => /en-(gb|us)/i.test(voice.lang)) || english.find((voice) => /en-in/i.test(voice.lang)) || english[0];
}

function formatClock(date) {
  return new Intl.DateTimeFormat("en-IN", { hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false }).format(date);
}

export default function App() {
  const [listening, setListening] = useState(false);
  const [always, setAlways] = useState(false);
  const [text, setText] = useState("");
  const [log, setLog] = useState([]);
  const [appName, setAppName] = useState("");
  const [appPath, setAppPath] = useState("");
  const [msg, setMsg] = useState("");
  const [now, setNow] = useState(new Date());
  const [panel, setPanel] = useState("activity");
  const [launcherOpen, setLauncherOpen] = useState(false);
  const [search, setSearch] = useState("");
  const [busy, setBusy] = useState(false);
  const recRef = useRef(null);
  const searchRef = useRef(null);
  const commandRef = useRef(null);
  const alwaysRef = useRef(false);
  const speakingRef = useRef(false);
  const voiceRef = useRef([]);
  const speechIdRef = useRef(0);
  const requestRef = useRef(null);

  useEffect(() => {
    if (!("speechSynthesis" in window)) return undefined;
    const loadVoices = () => { voiceRef.current = window.speechSynthesis.getVoices(); };
    loadVoices();
    window.speechSynthesis.addEventListener?.("voiceschanged", loadVoices);
    return () => window.speechSynthesis.removeEventListener?.("voiceschanged", loadVoices);
  }, []);

  const speak = useCallback((s) => {
    if (!("speechSynthesis" in window)) return;
    const speechId = ++speechIdRef.current;
    speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(String(s).replace(/\s+/g, " ").trim().slice(0, 360));
    const voice = preferredJarvisVoice(voiceRef.current.length ? voiceRef.current : speechSynthesis.getVoices());
    u.lang = voice?.lang || "en-US"; u.pitch = 0.78; u.rate = 1.08; u.volume = 1;
    if (voice) u.voice = voice;
    speakingRef.current = true;
    u.onend = u.onerror = () => {
      if (speechId === speechIdRef.current) setTimeout(() => {
        if (speechId === speechIdRef.current) speakingRef.current = false;
      }, 120);
    };
    speechSynthesis.speak(u);
    speechSynthesis.resume();
  }, []);

  const send = useCallback(async (cmd) => {
    if (!cmd.trim()) return;
    requestRef.current?.abort();
    const controller = new AbortController();
    requestRef.current = controller;
    setBusy(true); setMsg("Processing command...");
    try {
      const conversation = log.slice(0, 12).reverse().flatMap((item) => [
        { role: "user", content: item.text },
        { role: "assistant", content: item.reply },
      ]);
      const r = await fetch(`${API}/api/command`, { method: "POST", headers, body: JSON.stringify({ text: cmd, conversation }), signal: controller.signal });
      let data = await r.json(); let ok = r.ok;
      if (r.ok && data.requires_confirmation) {
        if (!window.confirm(`${data.reply}\n\nConfirm this action?`)) {
          const reply = "Action cancelled.";
          setLog((l) => [{ text: cmd, reply, ok: false }, ...l].slice(0, 30)); speak(reply); setMsg("Command cancelled"); return;
        }
        const confirmed = await fetch(`${API}/api/command/confirm`, { method: "POST", headers, body: JSON.stringify({ action_id: data.action_id }), signal: controller.signal });
        data = await confirmed.json(); ok = confirmed.ok;
      }
      const reply = ok ? data.reply : data.detail || "Server error";
      setLog((l) => [{ text: cmd, reply, ok: ok && data.ok }, ...l].slice(0, 30));
      setMsg(ok ? "Command executed" : "Command could not be completed"); speak(reply);
    } catch (error) {
      if (error.name === "AbortError") return;
      const reply = "Backend connection could not be established.";
      setLog((l) => [{ text: cmd, reply, ok: false }, ...l]); setMsg("Offline — backend unavailable"); speak(reply);
    } finally {
      if (requestRef.current === controller) requestRef.current = null;
      if (requestRef.current === null) setBusy(false);
    }
  }, [log, speak]);

  const onSpeech = useCallback((heard) => {
    if (speakingRef.current) return;
    let cmd = heard.trim();
    if (alwaysRef.current) { if (!/jarvis/i.test(cmd)) return; cmd = cmd.replace(/jarvis/gi, "").trim(); if (!cmd) return speak("At your service."); }
    send(cmd);
  }, [send, speak]);

  const start = useCallback(() => {
    if (!SR) return setMsg("Use Chrome or Edge to enable voice recognition.");
    if (recRef.current) return;
    const rec = new SR(); rec.lang = "en-IN"; rec.continuous = alwaysRef.current; rec.interimResults = false;
    rec.onresult = (e) => onSpeech(e.results[e.results.length - 1][0].transcript);
    rec.onerror = (e) => setMsg(({ "not-allowed": "Allow microphone access to continue.", "no-speech": "No speech detected. Try again.", network: "Speech recognition needs an internet connection." })[e.error] || `Voice error: ${e.error}`);
    rec.onend = () => { if (alwaysRef.current && recRef.current === rec) { try { rec.start(); } catch { /* already active */ } } else { recRef.current = null; setListening(false); } };
    recRef.current = rec; rec.start(); setListening(true); setMsg("Listening for your command...");
  }, [onSpeech]);

  const stop = useCallback(() => { const rec = recRef.current; recRef.current = null; rec?.stop(); setListening(false); }, []);
  const toggleAlways = () => { const next = !always; setAlways(next); alwaysRef.current = next; stop(); if (next) setTimeout(start, 200); };
  const loadHistory = useCallback(async () => { try { const r = await fetch(`${API}/api/history?limit=10`, { headers }); if (r.ok) { const items = await r.json(); setLog(items.map((i) => ({ text: i.text, reply: i.reply, ok: i.ok }))); } } catch { /* backend offline */ } }, []);
  useEffect(() => { loadHistory(); const timer = setInterval(() => setNow(new Date()), 1000); return () => { recRef.current?.stop(); clearInterval(timer); }; }, [loadHistory]);
  const addApp = async (e) => { e.preventDefault(); try { const r = await fetch(`${API}/api/apps`, { method: "POST", headers, body: JSON.stringify({ name: appName, path: appPath }) }); const d = await r.json(); setMsg(r.ok ? `${d.name} is now linked to the system.` : d.detail || "App could not be added."); if (r.ok) { setAppName(""); setAppPath(""); } } catch { setMsg("Backend connection could not be established."); } };
  const submit = (e) => { e.preventDefault(); send(text); setText(""); };
  const quickCommands = ["Open Chrome", "System status", "Take screenshot", "What time is it?"];
  const runQuick = (command) => { setLauncherOpen(false); setSearch(""); send(command); };
  useEffect(() => {
    const onKey = (event) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") { event.preventDefault(); setLauncherOpen((open) => !open); }
      if (event.key === "Escape") { setLauncherOpen(false); setPanel("activity"); }
      if (event.key === "/" && !["INPUT", "TEXTAREA"].includes(document.activeElement?.tagName)) { event.preventDefault(); commandRef.current?.focus(); }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);
  useEffect(() => { if (launcherOpen) setTimeout(() => searchRef.current?.focus(), 30); }, [launcherOpen]);

  return <main className="jarvis-shell">
    <div className="noise" /><div className="horizon" />
    <header className="topbar">
      <div className="brand"><span className="brand-mark">J</span><span>J.A.R.V.I.S <em>v4.0</em></span></div>
      <div className="top-status"><span className="signal" /> SYSTEMS NOMINAL <span className="separator">/</span> {formatClock(now)}</div>
      <button className="profile launcher-trigger" onClick={() => setLauncherOpen(true)} aria-label="Open command center">⌘K</button>
    </header>

    <section className="hud-grid">
      <aside className="side left-side">
        <div className="data-card intro-card"><span className="eyebrow">STARK INDUSTRIES</span><h1>GOOD <span>EVENING</span></h1><p>{now.toLocaleDateString("en-IN", { weekday: "long", day: "numeric", month: "long" })}</p></div>
        <div className="data-card metric-card"><div className="card-head"><span>CORE TEMPERATURE</span><b>OPTIMAL</b></div><strong>37.6<span>°C</span></strong><div className="line-chart"><i /><i /><i /><i /><i /><i /><i /><i /><i /><i /><i /><i /></div></div>
        <div className="data-card system-card"><div className="card-head"><span>SUIT SYSTEMS</span><b>ONLINE</b></div>{[["ARC REACTOR", 98], ["NEURAL LINK", 87], ["SATELLITE UPLINK", 72]].map(([label, value]) => <div className="system-row" key={label}><span>{label}</span><b>{value}%</b><div><i style={{ width: `${value}%` }} /></div></div>)}</div>
      </aside>

      <section className="command-core">
        <div className="reticle"><span className="cross horizontal" /><span className="cross vertical" /><div className="orbit orbit-one" /><div className="orbit orbit-two" /><div className="orbit orbit-three" />
          <button className={`reactor ${listening ? "active" : ""}`} onClick={listening && !always ? stop : start} aria-label={listening ? "Stop listening" : "Start listening"}><span className="reactor-ring" /><span className="reactor-inner"><span>{listening ? "LIVE" : "TAP"}</span><small>{listening ? "LISTENING" : "TO SPEAK"}</small></span></button>
          <span className="coord c1">X: 41.827</span><span className="coord c2">Y: 28.442</span><span className="coord c3">Z: 08.132</span>
        </div>
        <div className="core-copy"><span className="eyebrow"><i className={listening ? "live-dot" : ""} /> {listening ? "VOICE INTERFACE ACTIVE" : "VOICE INTERFACE STANDBY"}</span><h2>How can I help, <span>sir?</span></h2><p>{msg || "Tap the reactor core, or type a command below."}</p></div>
        <div className={`waveform ${listening ? "listening" : ""}`}>{bars.map((bar) => <i key={bar} style={{ "--i": bar }} />)}</div>
        <form className={`command-form ${busy ? "is-busy" : ""}`} onSubmit={submit}><span>&gt;_</span><input ref={commandRef} value={text} onChange={(e) => setText(e.target.value)} placeholder="Enter a command · press / to focus" /><button type="submit" disabled={busy || !text.trim()}>{busy ? "WORKING…" : "EXECUTE"} <b>↵</b></button></form>
        <label className="always-toggle"><input type="checkbox" checked={always} onChange={toggleAlways} /><span /><b>WAKE WORD</b><em>{always ? "JARVIS ACTIVE" : "DISABLED"}</em></label>
      </section>

      <aside className="side right-side">
        <div className="data-card location-card"><div className="card-head"><span>LOCATION TRACKING</span><b>LIVE</b></div><div className="map"><span className="map-grid" /><span className="map-point"><i /></span><span className="map-label">MALIBU, CA<br /><b>34.0259° N / 118.7798° W</b></span></div></div>
        <div className="data-card activity-card"><div className="card-head"><span>ACTIVITY LOG</span><button onClick={() => setPanel("history")}>VIEW ALL</button></div><div className="log-list">{log.length ? log.slice(0, 3).map((l, i) => <div className={`log-entry ${l.ok ? "" : "error"}`} key={i}><span>{l.ok ? "✓" : "!"}</span><div><b>{l.text}</b><small>{l.reply}</small></div></div>) : <p className="empty-log">Awaiting your first command...</p>}</div></div>
        <div className="data-card quick-card"><span>QUICK COMMANDS</span><div>{quickCommands.slice(0, 3).map((item) => <button key={item} onClick={() => send(item)}>{item}<b>›</b></button>)}</div><button className="open-launcher" onClick={() => setLauncherOpen(true)}>OPEN COMMAND CENTER <b>⌘K</b></button></div>
      </aside>
    </section>
    <footer><span>JARVIS OS // PRIVATE NETWORK</span><span>SECURE ENCRYPTION <i>●</i></span></footer>
    {panel === "history" && <div className="overlay" onMouseDown={(e) => e.target === e.currentTarget && setPanel("activity")}><section className="dialog history-dialog" role="dialog" aria-modal="true" aria-label="Activity history"><div className="dialog-head"><div><span className="eyebrow">SYSTEM RECORD</span><h2>Activity history</h2></div><button className="close-dialog" onClick={() => setPanel("activity")} aria-label="Close">×</button></div><div className="full-history">{log.length ? log.map((item, i) => <article className={`history-item ${item.ok ? "" : "error"}`} key={`${item.text}-${i}`}><span>{item.ok ? "✓" : "!"}</span><div><b>{item.text}</b><p>{item.reply}</p></div></article>) : <p className="empty-log">No commands recorded yet.</p>}</div></section></div>}
    {launcherOpen && <div className="overlay launcher-overlay" onMouseDown={(e) => e.target === e.currentTarget && setLauncherOpen(false)}><section className="dialog launcher-dialog" role="dialog" aria-modal="true" aria-label="Command center"><div className="launcher-search"><span>⌕</span><input ref={searchRef} value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search actions or type a command…" onKeyDown={(e) => { if (e.key === "Enter" && search.trim()) runQuick(search.trim()); }} /><kbd>ESC</kbd></div><div className="launcher-content"><span className="eyebrow">QUICK ACTIONS</span>{quickCommands.filter((item) => item.toLowerCase().includes(search.toLowerCase())).map((item, i) => <button className="launcher-action" key={item} onClick={() => runQuick(item)}><span className="action-icon">{["↗", "◉", "▣", "◷"][i]}</span><span>{item}<small>Run with J.A.R.V.I.S</small></span><b>↵</b></button>)}{search && <button className="launcher-action custom-action" onClick={() => runQuick(search)}><span className="action-icon">⌘</span><span>Run “{search}”<small>Send as a custom command</small></span><b>↵</b></button>}<div className="launcher-hint"><span><kbd>↵</kbd> run action</span><span><kbd>/</kbd> focus command</span><span><kbd>Ctrl K</kbd> open launcher</span></div></div></section></div>}
    <form className="app-linker" onSubmit={addApp}><span>LINK APPLICATION</span><input value={appName} onChange={(e) => setAppName(e.target.value)} placeholder="App name" required /><input value={appPath} onChange={(e) => setAppPath(e.target.value)} placeholder="Executable path" required /><button>ADD</button></form>
  </main>;
}
