import { useState } from "react";
import {
  AlertTriangle,
  Check,
  Flag,
  Printer,
  Share2,
  ShieldAlert,
  ShieldCheck,
  ThumbsDown,
  ThumbsUp,
} from "lucide-react";
import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Link } from "react-router-dom";
import { useSession } from "../context/Session";
import { RiskGauge } from "./RiskGauge";

export function Highlights({ text, flags }) {
  const characters = Array.from(text);
  const ranges = [...flags].sort((a, b) => a.start - b.start || b.weight - a.weight);
  const boundaries = [
    ...new Set([0, characters.length, ...ranges.flatMap((range) => [range.start, range.end])]),
  ].sort((a, b) => a - b);
  return (
    <p className="evidence">
      {boundaries.slice(0, -1).map((start, i) => {
        const end = boundaries[i + 1];
        const value = characters.slice(start, end).join("");
        const strongest = ranges
          .filter((range) => range.start <= start && range.end >= end)
          .sort((a, b) => b.weight - a.weight)[0];
        return strongest ? (
          <mark
            key={start}
            className={strongest.weight >= 35 ? "flag-strong" : "flag-watch"}
            title={strongest.key}
          >
            {value}
          </mark>
        ) : (
          <span key={start}>{value}</span>
        );
      })}
    </p>
  );
}

export default function Result({ result }) {
  const { api, user, language, setLanguage, notify } = useSession();
  const [pending, setPending] = useState(false);
  const [feedback, setFeedback] = useState(null);
  const [submitted, setSubmitted] = useState(false);
  const [confirmReport, setConfirmReport] = useState(false);
  const [error, setError] = useState("");
  const { verdict, category, score } = result;
  const Icon =
    verdict === "Safe" ? ShieldCheck : verdict === "Suspicious" ? AlertTriangle : ShieldAlert;
  const chart = [
    { name: "Rules", value: result.breakdown.rules, color: "#078b72" },
    { name: "ML", value: result.breakdown.model, color: "#5279d9" },
    { name: "Context", value: result.breakdown.context, color: "#d79624" },
  ];

  async function send(path, correct) {
    setPending(true);
    setError("");
    try {
      await api(path, {
        method: "POST",
        body: {
          token: result.token,
          text: result.text,
          ...(correct === undefined ? {} : { correct }),
        },
      });
      if (correct === undefined) {
        setSubmitted(true);
        setConfirmReport(false);
        notify("Report sent for moderation.");
      } else {
        setFeedback(correct);
        notify("Feedback saved.");
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setPending(false);
    }
  }

  async function share() {
    const summary = `ScamShield AI · ${verdict} (${score}/100)${category === "Safe" ? "" : " · " + category}\n${result.actions[language].join("\n")}`;
    try {
      if (navigator.share) await navigator.share({ title: "ScamShield AI result", text: summary });
      else {
        await navigator.clipboard.writeText(summary);
        notify("Result summary copied.");
      }
    } catch (err) {
      if (err.name !== "AbortError")
        setError("Sharing is unavailable in this browser. Try the print summary.");
    }
  }

  return (
    <section id="result" className="result" aria-label="Scan result" tabIndex={-1}>
      <div className={`verdict-banner ${verdict.toLowerCase()}`}>
        <div className="verdict-icon">
          <Icon size={30} />
        </div>
        <div>
          <span className="eyebrow">Scan result</span>
          <h2>{verdict}</h2>
          <p>{category === "Safe" ? "Few strong warning signs were detected." : category}</p>
        </div>
        <RiskGauge score={score} verdict={verdict} />
      </div>
      <div className="result-grid">
        <article className="card evidence-card">
          <h3>{result.kind === "url" ? "Submitted link" : "Message evidence"}</h3>
          {result.hostname && (
            <p className="muted">Hostname: {result.hostname} · Registration age unknown</p>
          )}
          <Highlights text={result.text} flags={result.flags} />
        </article>
        <article className="card breakdown-card">
          <h3>Score contributions</h3>
          <p>
            Rules {chart[0].value} · ML {chart[1].value} · Context {chart[2].value}
          </p>
          <div className="chart-container" aria-hidden="true">
            <ResponsiveContainer width="100%" height={122}>
              <BarChart data={chart} layout="vertical" margin={{ left: 0, right: 10 }}>
                <XAxis type="number" domain={[0, 100]} hide />
                <YAxis
                  type="category"
                  dataKey="name"
                  width={64}
                  tickLine={false}
                  axisLine={false}
                />
                <Tooltip />
                <Bar dataKey="value" radius={5}>
                  {chart.map((entry) => (
                    <Cell key={entry.name} fill={entry.color} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
          {result.model_probability === null && <p className="muted">Rules-based scan</p>}
        </article>
        <article className="card">
          <div className="card-title-row">
            <h3>{language === "hi" ? "यह जोखिम क्यों है?" : "Why this verdict?"}</h3>
            <button
              type="button"
              className="button secondary compact no-print"
              onClick={() => setLanguage(language === "en" ? "hi" : "en")}
            >
              {language === "en" ? "हिंदी" : "English"}
            </button>
          </div>
          <ul className="reason-list" lang={language}>
            {result.reasons[language].map((reason) => (
              <li key={reason}>{reason}</li>
            ))}
          </ul>
        </article>
        <article className="card">
          <h3>{language === "hi" ? "आप क्या करें" : "What you should do"}</h3>
          <ul className="check-list" lang={language}>
            {result.actions[language].map((action) => (
              <li key={action}>
                <Check size={17} /> <span>{action}</span>
              </li>
            ))}
          </ul>
        </article>
      </div>
      <div className="result-tools no-print">
        <button className="button secondary compact" onClick={() => window.print()}>
          <Printer size={17} /> Print / Save PDF
        </button>
        <button className="button secondary compact" onClick={share}>
          <Share2 size={17} /> Share summary
        </button>
        {result.token &&
          verdict !== "Safe" &&
          (user ? (
            <button
              className="button secondary compact"
              disabled={submitted}
              onClick={() => setConfirmReport(!confirmReport)}
            >
              <Flag size={17} /> {submitted ? "Report submitted" : "Report this scam"}
            </button>
          ) : (
            <Link className="text-button" to="/login">
              Sign in to report a scam
            </Link>
          ))}
        {result.token && (
          <div className="feedback">
            <span>Was this correct?</span>
            <button
              disabled={pending}
              className="icon-button"
              aria-label="Yes, correct"
              aria-pressed={feedback === true}
              onClick={() => send("/feedback", true)}
            >
              <ThumbsUp size={17} />
            </button>
            <button
              disabled={pending}
              className="icon-button"
              aria-label="No, incorrect"
              aria-pressed={feedback === false}
              onClick={() => send("/feedback", false)}
            >
              <ThumbsDown size={17} />
            </button>
          </div>
        )}
      </div>
      {confirmReport && (
        <div className="card no-print">
          <p>
            ScamShield masks common identifiers and sends the text to a moderator. Approved reports
            may appear on the public feed. Submit only if you are comfortable sharing a redacted
            version.
          </p>
          <button
            className="button primary compact"
            disabled={pending}
            onClick={() => send("/community/reports")}
          >
            Submit for review
          </button>
        </div>
      )}
      {error && (
        <p className="error-panel no-print" role="alert">
          {error}
        </p>
      )}
      <p className="muted disclaimer">
        ScamShield provides risk guidance. Verify unexpected requests independently.
      </p>
    </section>
  );
}
