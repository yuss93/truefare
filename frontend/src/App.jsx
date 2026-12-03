import React, { useEffect, useRef, useState } from "react";
import { getTranslations } from "./i18n.js";

const API = import.meta.env.VITE_API_URL || "";
const money = (n) => `$${Number(n).toFixed(2)}`;
const LOGO = `${import.meta.env.BASE_URL}TrueFare_logo.png`;
const LANGUAGES = [["en", "English"], ["es", "Español"], ["bn", "বাংলা (beta)"]];

const FIELDS = [
  ["gross_earnings", "gross"], ["tips", "tips"], ["hours_online", "hours"], ["total_miles", "miles"],
  ["gas_cost", "gas"], ["other_expenses", "other"], ["passenger_miles", "pmiles"], ["passenger_minutes", "pmins"],
];

function errorDetail(detail, fallback) {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail.map((item) => errorDetail(item, fallback)).join("; ") || fallback;
  }
  if (detail && typeof detail.msg === "string") {
    const field = Array.isArray(detail.loc) ? detail.loc.at(-1) : null;
    return field && field !== "body" ? `${field}: ${detail.msg}` : detail.msg;
  }
  if (detail && typeof detail.message === "string") return detail.message;
  return fallback;
}

async function readResponse(response, fallback) {
  const data = await response.json().catch(() => null);
  if (!response.ok) throw new Error(errorDetail(data?.detail, fallback));
  if (data == null) throw new Error(fallback);
  return data;
}

function requestError(error, t) {
  return error instanceof TypeError ? t.networkError : error.message || t.requestError;
}

function modelName(model) {
  if (typeof model !== "string" || !model.trim()) return null;
  if (model.startsWith("ibm/granite")) return "IBM Granite";
  if (model === "meta-llama/llama-3-3-70b-instruct") return "Meta Llama 3.3";
  return model;
}

async function post(path, body, fallback) {
  const r = await fetch(`${API}${path}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  return readResponse(r, fallback);
}

export default function App() {
  const [lang, setLang] = useState("en");
  const t = getTranslations(lang);
  useEffect(() => { document.documentElement.lang = lang; }, [lang]);
  const [form, setForm] = useState({ gross_earnings: "", tips: "", hours_online: "", total_miles: "", gas_cost: "", other_expenses: "", passenger_miles: "", passenger_minutes: "" });
  const [week, setWeek] = useState(null);
  const [csvName, setCsvName] = useState("");
  const [calculating, setCalculating] = useState(false);
  const [q, setQ] = useState("");
  const [chat, setChat] = useState([]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [uploading, setUploading] = useState(false);
  const [uploadErr, setUploadErr] = useState("");
  const fileRef = useRef(null);

  async function calculate(e) {
    e.preventDefault();
    if (calculating || uploading) return;
    setErr("");
    if (!Number.isFinite(Number(form.hours_online)) || Number(form.hours_online) <= 0) {
      setErr(t.hoursRequired);
      return;
    }
    const body = Object.fromEntries(Object.entries(form).filter(([, v]) => v !== "").map(([k, v]) => [k, Number(v)]));
    setCalculating(true);
    try {
      setWeek(await post("/api/week", body, t.requestError));
      setCsvName("");
      setUploadErr("");
    } catch (x) { setErr(requestError(x, t)); }
    finally { setCalculating(false); }
  }

  async function uploadCsv(e) {
    e.preventDefault();
    if (uploading || calculating) return;
    setUploadErr("");
    const file = fileRef.current?.files?.[0];
    if (!file) { setUploadErr(t.chooseFile); return; }

    // Frontend validation — catches the most common mistakes before the network round-trip.
    const hours = Number(form.hours_online);
    if (!form.hours_online || !Number.isFinite(hours) || hours <= 0) {
      setUploadErr(t.hoursRequired);
      return;
    }
    const gas = form.gas_cost === "" ? 0 : Number(form.gas_cost);
    const other = form.other_expenses === "" ? 0 : Number(form.other_expenses);
    if (!Number.isFinite(gas) || gas < 0 || !Number.isFinite(other) || other < 0) {
      setUploadErr(t.costsInvalid);
      return;
    }

    const fd = new FormData();
    fd.append("file", file);
    fd.append("hours_online", String(hours));
    fd.append("gas_cost", String(gas));
    fd.append("other_expenses", String(other));
    setUploading(true);
    try {
      const r = await fetch(`${API}/api/week/csv`, { method: "POST", body: fd });
      setWeek(await readResponse(r, t.requestError));
      setCsvName(file.name);
      setErr("");
    } catch (x) {
      setUploadErr(`${t.uploadError}: ${requestError(x, t)}`);
    }
    finally { setUploading(false); }
  }

  async function ask(question) {
    if (!question.trim() || busy || uploading || calculating) return;
    setBusy(true); setErr(""); setQ("");
    setChat((c) => [...c, { role: "user", text: question, lang }]);
    try {
      const res = await post("/api/ask", { question, lang, week }, t.requestError);
      setChat((c) => [...c, { role: "bot", text: res.answer, sources: res.sources, model: res.model, lang }]);
    } catch (x) { setErr(requestError(x, t)); }
    finally { setBusy(false); }
  }

  return (
    <main>
      <header>
        <div className="brand">
          <img className="brand-logo" src={LOGO} width="56" height="56" alt="" />
          <div>
            <h1>TrueFare</h1>
            <p className="muted">{t.tagline}</p>
          </div>
        </div>
        <nav className="languages" aria-label={t.languageLabel}>
          {LANGUAGES.map(([code, label]) => (
            <button key={code} type="button" className="lang" lang={code} aria-pressed={lang === code}
              onClick={() => { setLang(code); setErr(""); setUploadErr(""); }}>{label}</button>
          ))}
        </nav>
      </header>
      {lang === "bn" && <p className="beta-note">{t.languageBetaNotice}</p>}
      <p className="notice">{t.notice}</p>

      <section className="card">
        <h2>{t.week}</h2>
        <form onSubmit={calculate} className="grid" aria-busy={calculating}>
          {FIELDS.map(([k, label]) => (
            <label key={k}>{t[label]}
              <input name={k} type="number" inputMode="decimal" min="0" step="any" value={form[k]} required={["gross_earnings", "hours_online", "total_miles"].includes(k)}
                onChange={(e) => setForm({ ...form, [k]: e.target.value })} />
            </label>
          ))}
          <button type="submit" disabled={calculating || uploading}>{calculating ? t.calculating : t.calc}</button>
        </form>

        <details className="csv-upload">
          <summary>{t.uploadCsv}</summary>
          <form onSubmit={uploadCsv} className="csv-form" aria-busy={uploading}>
            <p id="csv-columns" className="muted hint">{t.uploadHint}</p>
            <label className="file-label">
              {t.csvFile}
              <input name="trip_csv" type="file" accept=".csv,text/csv" ref={fileRef} required aria-describedby="csv-columns csv-form-help" />
            </label>
            <p id="csv-form-help" className="muted hint">{t.csvFormHint}</p>
            <button type="submit" disabled={uploading || calculating}>
              {uploading ? t.uploading : t.uploadBtn}
            </button>
            {uploadErr && <p className="error" role="alert">{uploadErr}</p>}
          </form>
        </details>
        {week && csvName && <p className="csv-success" role="status">
          <strong>{t.csvImported} {csvName}</strong>
          <span>{t.csvImportedHint}</span>
        </p>}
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
        <div className="chips">{t.suggestions.map((s) => <button key={s} type="button" className="chip" disabled={busy || uploading || calculating} onClick={() => ask(s)}>{s}</button>)}</div>
        <div className="chat" role="log" aria-live="polite" aria-label={t.ask}>
          {chat.map((m, i) => (
            <div key={i} className={`msg ${m.role}`}>
              <p className="message-text" lang={m.lang}>{m.text}</p>
              {m.sources?.length > 0 && (
                <div className="source-block">
                  <p className="source-heading">{t.sources}</p>
                  <ol className="sources">{m.sources.map((s, j) => <li key={j}><a href={s.url} target="_blank" rel="noreferrer">{s.label}</a></li>)}</ol>
                </div>
              )}
              {m.role === "bot" && modelName(m.model) && <p className="model-label">{t.answeredBy} <span title={m.model}>{modelName(m.model)}</span></p>}
            </div>
          ))}
          {busy && <div className="msg bot muted">{t.thinking}</div>}
        </div>
        <form onSubmit={(e) => { e.preventDefault(); ask(q); }} className="ask">
          <input name="question" aria-label={t.questionLabel} value={q} onChange={(e) => setQ(e.target.value)} placeholder={t.placeholder} maxLength={500} />
          <button type="submit" disabled={busy || uploading || calculating || !q.trim()}>{t.send}</button>
        </form>
      </section>
      {err && <p className="error" role="alert">{err}</p>}
    </main>
  );
}

function Stat({ label, value, big, warn }) {
  return <div className={`stat ${big ? "big" : ""} ${warn ? "warn" : ""}`}><span>{label}</span><strong>{value}</strong></div>;
}
