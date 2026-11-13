import { useState } from "react";
import { T } from "./i18n.js";

const API = import.meta.env.VITE_API_URL || "";
const money = (n) => `$${Number(n).toFixed(2)}`;

const FIELDS = [
  ["gross_earnings", "gross"], ["tips", "tips"], ["hours_online", "hours"], ["total_miles", "miles"],
  ["gas_cost", "gas"], ["other_expenses", "other"], ["passenger_miles", "pmiles"], ["passenger_minutes", "pmins"],
];

async function post(path, body) {
  const r = await fetch(`${API}${path}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.statusText);
  return r.json();
}

export default function App() {
  const [lang, setLang] = useState("en");
  const t = T[lang];
  const [form, setForm] = useState({ gross_earnings: "", tips: "", hours_online: "", total_miles: "", gas_cost: "", other_expenses: "", passenger_miles: "", passenger_minutes: "" });
  const [week, setWeek] = useState(null);
  const [q, setQ] = useState("");
  const [chat, setChat] = useState([]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");

  async function calculate(e) {
    e.preventDefault();
    setErr("");
    const body = Object.fromEntries(Object.entries(form).filter(([, v]) => v !== "").map(([k, v]) => [k, Number(v)]));
    try { setWeek(await post("/api/week", body)); } catch (x) { setErr(x.message); }
  }

  async function ask(question) {
    if (!question.trim() || busy) return;
    setBusy(true); setErr(""); setQ("");
    setChat((c) => [...c, { role: "user", text: question }]);
    try {
      const res = await post("/api/ask", { question, lang, week });
      setChat((c) => [...c, { role: "bot", text: res.answer, sources: res.sources }]);
    } catch (x) { setErr(x.message); }
    setBusy(false);
  }

  return (
    <main>
      <header>
        <div>
          <h1>TrueFare</h1>
          <p className="muted">{t.tagline}</p>
        </div>
        <button className="lang" onClick={() => setLang(lang === "en" ? "es" : "en")}>{lang === "en" ? "Español" : "English"}</button>
      </header>
      <p className="notice">{t.notice}</p>

      <section className="card">
        <h2>{t.week}</h2>
        <form onSubmit={calculate} className="grid">
          {FIELDS.map(([k, label]) => (
            <label key={k}>{t[label]}
              <input type="number" min="0" step="any" value={form[k]} required={["gross_earnings", "hours_online", "total_miles"].includes(k)}
                onChange={(e) => setForm({ ...form, [k]: e.target.value })} />
            </label>
          ))}
          <button type="submit">{t.calc}</button>
        </form>
        {week && (
          <div className="stats">
            <Stat label={t.cashHourly} value={money(week.cash_hourly)} />
            <Stat label={t.trueHourly} value={money(week.true_hourly)} big />
            <Stat label={t.deduction} value={money(week.mileage_deduction)} />
            <Stat label={t.setAside} value={money(week.suggested_set_aside)} />
            {week.tlc_minimum != null && (
              <Stat label={week.tlc_shortfall > 0 ? t.tlcShort : t.tlcOk} value={week.tlc_shortfall > 0 ? money(week.tlc_shortfall) : "✓"} warn={week.tlc_shortfall > 0} />
            )}
          </div>
        )}
      </section>

      <section className="card">
        <h2>{t.ask}</h2>
        <div className="chips">{t.suggestions.map((s) => <button key={s} className="chip" onClick={() => ask(s)}>{s}</button>)}</div>
        <div className="chat">
          {chat.map((m, i) => (
            <div key={i} className={`msg ${m.role}`}>
              <p>{m.text}</p>
              {m.sources?.length > 0 && (
                <ol className="sources">{m.sources.map((s, j) => <li key={j}><a href={s.url} target="_blank" rel="noreferrer">{s.label}</a></li>)}</ol>
              )}
            </div>
          ))}
          {busy && <div className="msg bot muted">{t.thinking}</div>}
        </div>
        <form onSubmit={(e) => { e.preventDefault(); ask(q); }} className="ask">
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder={t.placeholder} maxLength={500} />
          <button disabled={busy}>{t.send}</button>
        </form>
      </section>
      {err && <p className="error">{err}</p>}
    </main>
  );
}

function Stat({ label, value, big, warn }) {
  return <div className={`stat ${big ? "big" : ""} ${warn ? "warn" : ""}`}><span>{label}</span><strong>{value}</strong></div>;
}
