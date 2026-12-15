import { useState } from "react";
import { Download, Flag, Shield, ThumbsUp, TrendingUp } from "lucide-react";
import { Link, Navigate } from "react-router-dom";
import { LoadState, PageHeading, Pager } from "../components/Layout";
import { useSession } from "../context/Session";
import { useRemote } from "../hooks/useRemote";
import { categories, saveFile } from "../services/api";

export function Trending() {
  const [category, setCategory] = useState("");
  const [offset, setOffset] = useState(0);
  const [revision, setRevision] = useState(0);
  const [busy, setBusy] = useState("");
  const [voted, setVoted] = useState([]);
  const { user, api, notify } = useSession();
  const remote = useRemote(
    `/community/trending?category=${encodeURIComponent(category)}&offset=${offset}`,
    revision,
  );
  async function vote(pattern) {
    setBusy(pattern);
    try {
      await api(`/community/trending/${pattern}/vote`, { method: "POST" });
      setVoted((current) => [...current, pattern]);
      setRevision((current) => current + 1);
      notify("Thanks for confirming you saw this pattern.");
    } catch (error) {
      notify(error.message);
    } finally {
      setBusy("");
    }
  }

  return (
    <div className="shell page">
      <PageHeading icon={TrendingUp} tag="Community" title="Trending Scams">
        Browse scam patterns reported by the community and reviewed by a moderator.
      </PageHeading>
      <div className="field search-library">
        <label htmlFor="report-category">Category</label>
        <select
          id="report-category"
          value={category}
          onChange={(event) => {
            setCategory(event.target.value);
            setOffset(0);
          }}
        >
          <option value="">All categories</option>
          {categories.map((name) => (
            <option key={name}>{name}</option>
          ))}
        </select>
      </div>
      <LoadState {...remote}>
        {remote.data &&
          (remote.data.items.length ? (
            <>
              <div className="card-grid">
                {remote.data.items.map((item) => (
                  <article className="card trend-card" key={item.id}>
                    <span className="pill suspicious">{item.category}</span>
                    <p className="evidence">{item.text}</p>
                    <p className="muted">
                      {item.reports} {item.reports === 1 ? "report" : "reports"} · {item.votes}{" "}
                      confirmations
                    </p>
                    {user ? (
                      <button
                        className="button secondary compact"
                        disabled={busy === item.pattern || voted.includes(item.pattern)}
                        onClick={() => vote(item.pattern)}
                      >
                        <ThumbsUp size={16} />{" "}
                        {voted.includes(item.pattern) ? "Confirmed" : "I got this too"}
                      </button>
                    ) : (
                      <Link className="text-button" to="/login">
                        Sign in to confirm
                      </Link>
                    )}
                  </article>
                ))}
              </div>
              <Pager offset={offset} pageSize={20} total={remote.data.total} update={setOffset} />
            </>
          ) : (
            <section className="card empty-state">
              <Flag size={30} />
              <h2>No approved reports here yet</h2>
              <p>After a flagged scan, you can submit it to the community for review.</p>
              <Link className="button primary compact" to="/analyze">
                Open analyzer
              </Link>
            </section>
          ))}
      </LoadState>
    </div>
  );
}

export function Admin() {
  const { user } = useSession();
  return user?.admin ? <Moderator /> : <Navigate to="/dashboard" replace />;
}

function Moderator() {
  const { api, notify } = useSession();
  const [status, setStatus] = useState("pending");
  const [offset, setOffset] = useState(0);
  const [scanOffset, setScanOffset] = useState(0);
  const [revision, setRevision] = useState(0);
  const [busy, setBusy] = useState(false);
  const stats = useRemote("/admin/stats", revision);
  const reports = useRemote(`/admin/reports?status=${status}&offset=${offset}`, revision);
  const scans = useRemote(`/admin/scans?offset=${scanOffset}`, revision);

  async function change(path, options, message) {
    setBusy(true);
    try {
      await api(path, options);
      if (
        path.startsWith("/admin/reports/") &&
        offset &&
        reports.data?.items.length === 1 &&
        status
      )
        setOffset(offset - 50);
      setRevision((current) => current + 1);
      notify(message);
    } catch (error) {
      notify(error.message);
    } finally {
      setBusy(false);
    }
  }

  async function download() {
    try {
      saveFile(await api("/admin/feedback/export", { raw: true }), "feedback.csv");
    } catch (error) {
      notify(error.message);
    }
  }

  return (
    <>
      <PageHeading icon={Shield} tag="Moderation" title="Admin panel">
        Review reports, scan predictions and feedback.
      </PageHeading>
      <LoadState {...stats}>
        {stats.data && (
          <div className="stats-grid">
            {Object.entries(stats.data).map(([label, value]) => (
              <article className="card stat-card" key={label}>
                <p>{label[0].toUpperCase() + label.slice(1)}</p>
                <strong>{value}</strong>
              </article>
            ))}
          </div>
        )}
      </LoadState>
      <div className="card-title-row recent-heading">
        <h2>Community reports</h2>
        <div className="field">
          <label htmlFor="moderation-status">Status</label>
          <select
            id="moderation-status"
            value={status}
            onChange={(event) => {
              setStatus(event.target.value);
              setOffset(0);
            }}
          >
            <option value="">All reports</option>
            <option value="pending">Pending</option>
            <option value="approved">Approved</option>
            <option value="rejected">Rejected</option>
          </select>
        </div>
      </div>
      <p className="muted">
        Check for personal details and identifiable information before publishing.
      </p>
      <LoadState {...reports}>
        {reports.data && (
          <>
            <div className="mod-list">
              {reports.data.items.length ? (
                reports.data.items.map((item) => (
                  <article className="card" key={item.id}>
                    <span className="pill suspicious">
                      {item.category} · {item.status}
                    </span>
                    <p className="evidence">{item.text}</p>
                    <div className="button-row">
                      {["approved", "rejected", "pending"]
                        .filter((next) => next !== item.status)
                        .map((next) => (
                          <button
                            className="button secondary compact"
                            disabled={busy}
                            key={next}
                            onClick={() =>
                              change(
                                `/admin/reports/${item.id}`,
                                { method: "PATCH", body: { status: next } },
                                `Report marked ${next}.`,
                              )
                            }
                          >
                            {next === "approved"
                              ? "Approve"
                              : next === "rejected"
                                ? "Reject"
                                : "Return to queue"}
                          </button>
                        ))}
                    </div>
                  </article>
                ))
              ) : (
                <p className="card empty-state">There are no reports with this status.</p>
              )}
            </div>
            <Pager offset={offset} pageSize={50} total={reports.data.total} update={setOffset} />
          </>
        )}
      </LoadState>
      <div className="card-title-row recent-heading">
        <h2>Review predictions</h2>
        <button className="button secondary compact" onClick={download}>
          <Download size={16} /> Export feedback
        </button>
      </div>
      <LoadState {...scans}>
        {scans.data && (
          <>
            <div className="mod-list">
              {scans.data.items.length ? (
                scans.data.items.map((scan) => (
                  <article className="card" key={scan.id}>
                    <p className="evidence">{scan.text}</p>
                    <p>
                      {scan.verdict} · {scan.category} · {scan.score}/100
                    </p>
                    <button
                      className="button secondary compact"
                      disabled={busy}
                      onClick={() =>
                        change(
                          `/admin/scans/${scan.id}/wrong`,
                          { method: "POST" },
                          "Prediction marked as incorrect.",
                        )
                      }
                    >
                      Mark as wrong prediction
                    </button>
                  </article>
                ))
              ) : (
                <p className="card empty-state">No saved scans to review.</p>
              )}
            </div>
            <Pager
              offset={scanOffset}
              pageSize={30}
              total={scans.data.total}
              update={setScanOffset}
            />
          </>
        )}
      </LoadState>
    </>
  );
}
