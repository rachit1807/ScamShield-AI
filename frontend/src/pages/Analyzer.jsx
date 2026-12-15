import { useCallback, useEffect, useRef, useState } from "react";
import {
  ArrowRight,
  Image,
  Link2,
  LockKeyhole,
  MessageSquareText,
  ScanLine,
  Upload,
} from "lucide-react";
import { Link, useLocation } from "react-router-dom";
import { LoadState, PageHeading } from "../components/Layout";
import Result from "../components/Result";
import { useSession } from "../context/Session";
import { samples } from "../services/api";

const modes = [
  { id: "message", label: "Message", icon: MessageSquareText },
  { id: "url", label: "Link", icon: Link2 },
  { id: "screenshot", label: "Screenshot", icon: Image },
];

export default function Analyzer() {
  const location = useLocation();
  const { api, user, language } = useSession();
  const queryMode = new URLSearchParams(location.search).get("mode");
  const defaultMode = modes.some(({ id }) => id === queryMode) ? queryMode : "message";
  const [mode, setMode] = useState(location.state?.kind || defaultMode);
  const [text, setText] = useState(location.state?.text || "");
  const [ocr, setOcr] = useState("");
  const [file, setFile] = useState(null);
  const [unknown, setUnknown] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const autoRan = useRef(null);
  const controller = useRef(null);
  const resultCount = useRef(0);
  const [revision, setRevision] = useState(0);

  const run = useCallback(
    async (kind, input, unknownSender = false) => {
      controller.current?.abort();
      const active = new AbortController();
      controller.current = active;
      setError("");
      setResult(null);
      setPending(true);
      try {
        let body;
        if (kind === "screenshot") {
          body = new FormData();
          body.append("file", input);
          body.append("language", language);
        } else if (kind === "url") {
          body = { url: input.trim(), language };
        } else {
          body = { text: input.trim(), language, unknown_sender: unknownSender };
        }
        const scan = await api(`/analyze/${kind}`, { method: "POST", body, signal: active.signal });
        if (active.signal.aborted) return;
        if (kind === "screenshot") setOcr(scan.text);
        setResult(scan);
        setRevision(++resultCount.current);
      } catch (err) {
        if (!active.signal.aborted) setError(err.message);
      } finally {
        if (!active.signal.aborted) setPending(false);
      }
    },
    [api, language],
  );

  useEffect(() => {
    if (location.state?.run && autoRan.current !== location.key) {
      autoRan.current = location.key;
      setMode(location.state.kind);
      setText(location.state.text);
      run(location.state.kind, location.state.text);
    }
  }, [location.key, location.state, run]);

  useEffect(() => {
    if (result) document.getElementById("result")?.focus({ preventScroll: true });
  }, [result]);

  function pickMode(next) {
    controller.current?.abort();
    setMode(next);
    setText("");
    setOcr("");
    setFile(null);
    setPending(false);
    setError("");
    setResult(null);
  }

  function changeFile(event) {
    const next = event.target.files[0];
    setOcr("");
    if (!next) {
      setFile(null);
      return;
    }
    if (
      next.size > 5 * 1024 * 1024 ||
      !["image/png", "image/jpeg", "image/webp"].includes(next.type)
    ) {
      event.target.value = "";
      setFile(null);
      setError("Choose a PNG, JPEG or WebP image under 5 MB.");
      return;
    }
    setError("");
    setFile(next);
  }

  function submit(event) {
    event.preventDefault();
    if (mode === "screenshot" ? file : text.trim())
      run(mode, mode === "screenshot" ? file : text, unknown);
  }

  return (
    <div className="shell page analyzer-page">
      <PageHeading icon={ScanLine} tag="Scam analyzer" title="Check before you trust.">
        Scan a suspicious message, URL or screenshot for warning signs.
      </PageHeading>
      <section className="card analyzer-card" aria-label="Scanner">
        <div className="mode-selector" aria-label="Scan mode">
          {modes.map(({ id, icon: Icon, label }) => (
            <button key={id} type="button" aria-pressed={mode === id} onClick={() => pickMode(id)}>
              <Icon size={18} /> {label}
            </button>
          ))}
        </div>
        <form onSubmit={submit}>
          {mode === "screenshot" ? (
            <div className="upload-box">
              <Upload size={28} />
              <label htmlFor="scan-file">Choose a screenshot</label>
              <input
                type="file"
                id="scan-file"
                accept="image/png,image/jpeg,image/webp"
                onChange={changeFile}
                required
              />
              <small>PNG, JPEG or WebP, up to 5 MB. English and Hindi text.</small>
            </div>
          ) : (
            <div className="field">
              <label htmlFor="scan-value">
                {mode === "url" ? "Suspicious URL" : "Paste a message"}
              </label>
              {mode === "url" ? (
                <input
                  id="scan-value"
                  type="text"
                  inputMode="url"
                  maxLength={2048}
                  placeholder="https://example.com"
                  required
                  value={text}
                  onChange={(event) => setText(event.target.value)}
                />
              ) : (
                <textarea
                  id="scan-value"
                  rows="7"
                  maxLength={10000}
                  placeholder="Paste the full SMS or WhatsApp message here…"
                  required
                  value={text}
                  onChange={(event) => setText(event.target.value)}
                />
              )}
              <div className="form-meta">
                {mode === "message" && (
                  <label className="checkbox">
                    <input
                      type="checkbox"
                      checked={unknown}
                      onChange={(event) => setUnknown(event.target.checked)}
                    />{" "}
                    I don’t recognise the sender
                  </label>
                )}
                <span>
                  {text.length.toLocaleString()} / {mode === "url" ? "2,048" : "10,000"}
                </span>
              </div>
            </div>
          )}
          {mode !== "screenshot" && (
            <div className="sample-buttons">
              {samples
                .filter((sample) => sample.kind === mode)
                .map((sample) => (
                  <button
                    type="button"
                    key={sample.label}
                    className="button secondary compact"
                    onClick={() => setText(sample.text)}
                  >
                    {sample.label}
                  </button>
                ))}
            </div>
          )}
          <button className="button primary" type="submit" disabled={pending}>
            <ScanLine size={18} />{" "}
            {pending
              ? "Scanning…"
              : mode === "url"
                ? "Analyze link"
                : mode === "screenshot"
                  ? "Read and analyze"
                  : "Analyze message"}{" "}
            <ArrowRight size={17} />
          </button>
        </form>
        <p className="privacy-line">
          <LockKeyhole size={15} />{" "}
          {user
            ? "Scan text is saved to your private history."
            : "Guest scans aren’t saved in history."}{" "}
          <Link to="/privacy">Privacy details</Link>
        </p>
      </section>
      {mode === "screenshot" && ocr && (
        <section className="card ocr-editor">
          <div className="field">
            <label htmlFor="ocr-text">Extracted text</label>
            <textarea
              rows="5"
              id="ocr-text"
              value={ocr}
              maxLength={10000}
              onChange={(event) => setOcr(event.target.value)}
            />
          </div>
          <button
            className="button secondary"
            disabled={!ocr.trim() || pending}
            onClick={() => run("message", ocr)}
          >
            Re-analyze edited text
          </button>
        </section>
      )}
      <LoadState pending={pending} error={error}>
        {result && <Result key={revision} result={result} />}
      </LoadState>
    </div>
  );
}
