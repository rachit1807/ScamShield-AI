import { useState } from "react";
import {
  ArrowRight,
  ArrowUpRight,
  BadgeCheck,
  ChevronRight,
  Fingerprint,
  Image,
  Link2,
  LockKeyhole,
  MessageSquareText,
  ScanLine,
  ShieldCheck,
  ShieldQuestion,
  Sparkles,
} from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { samples } from "../services/api";

const features = [
  [
    MessageSquareText,
    "Message analyzer",
    "Find urgent demands, OTP requests and impersonation in SMS or WhatsApp text.",
    "/analyze",
  ],
  [
    Link2,
    "Offline link scanner",
    "Check for misleading hostnames and risky URL patterns without opening the link.",
    "/analyze?mode=url",
  ],
  [
    Image,
    "Screenshot reader",
    "Extract English and Hindi text from a screenshot and correct it before rescanning.",
    "/analyze?mode=screenshot",
  ],
];
const faq = [
  [
    "Can a low score guarantee that a message is safe?",
    "A low score means the scanner found few strong warning signs. Verify unexpected requests through an official app or a number you already trust.",
  ],
  [
    "Does ScamShield open the link I submit?",
    "The link scanner reads the address as text. It does not visit the page, follow redirects, or retrieve domain registration data.",
  ],
  [
    "Do I need to sign up?",
    "You can use all three scanners in guest mode. An account enables saved history, dashboard statistics and community reports.",
  ],
  [
    "What should I do after losing money?",
    "Contact your bank immediately, call 1930 to report financial cyber fraud and submit a report at cybercrime.gov.in. Keep messages and payment references as evidence.",
  ],
];

export default function Home() {
  const [message, setMessage] = useState("");
  const navigate = useNavigate();

  function scan(event) {
    event.preventDefault();
    if (message.trim())
      navigate("/analyze", { state: { text: message.trim(), kind: "message", run: true } });
  }

  return (
    <>
      <section className="hero">
        <div className="shell hero-grid">
          <div className="hero-copy">
            <span className="hero-tag">
              <span /> Scam protection for India
            </span>
            <h1>
              Think before
              <br />
              you <em>tap.</em>
            </h1>
            <p>
              Check a suspicious message, link or screenshot. See the red flags and what to do next,
              in English or Hindi.
            </p>
            <div className="hero-trust">
              <span>
                <LockKeyhole size={16} /> Private guest scans
              </span>
              <span>
                <BadgeCheck size={17} /> Links never opened
              </span>
            </div>
          </div>
          <div className="hero-scanner">
            <div className="scanner-head">
              <div className="scanner-icon">
                <ScanLine size={22} />
              </div>
              <div>
                <h2>Quick scan</h2>
                <p>Check an SMS or WhatsApp message</p>
              </div>
              <ShieldCheck size={20} className="muted scanner-shield" />
            </div>
            <form onSubmit={scan}>
              <label htmlFor="quick-message">Paste a message</label>
              <textarea
                id="quick-message"
                value={message}
                onChange={(event) => setMessage(event.target.value)}
                maxLength={10000}
                required
                placeholder="Paste the message you received…"
              />
              <div className="quick-example">
                <button
                  className="text-button"
                  type="button"
                  onClick={() => setMessage(samples[0].text)}
                >
                  <Sparkles size={15} /> Try an example
                </button>
                <span>{message.length.toLocaleString()} / 10,000</span>
              </div>
              <button className="button primary scan-button" type="submit">
                <ScanLine size={19} /> Analyze message <ArrowRight size={19} />
              </button>
            </form>
            <div className="scan-options">
              <Link to="/analyze?mode=url">
                <Link2 size={16} /> Check a link
              </Link>
              <Link to="/analyze?mode=screenshot">
                <Image size={16} /> Upload screenshot
              </Link>
            </div>
          </div>
        </div>
      </section>
      <div className="trust-strip">
        <div className="shell trust-grid">
          <span>
            <Fingerprint size={21} /> No account required
          </span>
          <span>
            <ShieldCheck size={21} /> 11 scam categories
          </span>
          <span>
            <MessageSquareText size={21} /> English + हिंदी
          </span>
        </div>
      </div>
      <section className="shell home-section">
        <div className="section-heading">
          <span className="eyebrow">How it works</span>
          <h2>From doubt to a decision.</h2>
        </div>
        <div className="card-grid">
          {[
            [
              ScanLine,
              "Submit something suspicious",
              "Paste text or a URL, or upload a screenshot.",
            ],
            [
              ShieldQuestion,
              "Review the risk score",
              "See which words or URL patterns influenced the verdict.",
            ],
            [
              BadgeCheck,
              "Choose what to do next",
              "Verify the request independently or follow the reporting guidance.",
            ],
          ].map(([Icon, title, description], index) => (
            <article className="card step-card" key={title}>
              <div className="feature-icon">
                <Icon size={23} />
              </div>
              <span className="step-number">0{index + 1}</span>
              <h3>{title}</h3>
              <p>{description}</p>
            </article>
          ))}
        </div>
      </section>
      <section className="home-section home-muted">
        <div className="shell">
          <div className="section-heading">
            <span className="eyebrow">Scanners</span>
            <h2>Check what came your way.</h2>
          </div>
          <div className="card-grid">
            {features.map(([Icon, title, description, path]) => (
              <Link className="card feature-card" to={path} key={title}>
                <div className="feature-icon">
                  <Icon size={23} />
                </div>
                <h3>{title}</h3>
                <p>{description}</p>
                <span>
                  Open scanner <ChevronRight size={17} />
                </span>
              </Link>
            ))}
          </div>
        </div>
      </section>
      <section className="shell home-section">
        <div className="section-heading">
          <span className="eyebrow">Example scams</span>
          <h2>Would you spot these?</h2>
        </div>
        <div className="card-grid">
          {samples.slice(0, 3).map((sample) => (
            <article className="card sample-card" key={sample.label}>
              <span className="pill suspicious">Practice example</span>
              <h3>{sample.label}</h3>
              <p>{sample.text}</p>
              <Link className="text-button" to="/analyze" state={{ ...sample, run: true }}>
                Analyze example <ArrowUpRight size={16} />
              </Link>
            </article>
          ))}
        </div>
      </section>
      <section className="shell home-section faq-section">
        <div className="section-heading">
          <span className="eyebrow">FAQ</span>
          <h2>Questions about scanning</h2>
        </div>
        <div className="faq-list">
          {faq.map(([question, answer]) => (
            <details key={question}>
              <summary>{question}</summary>
              <p>{answer}</p>
            </details>
          ))}
        </div>
      </section>
    </>
  );
}
