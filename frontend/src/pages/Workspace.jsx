import { useState } from "react";
import {
  Activity,
  ArrowUpRight,
  Download,
  Gauge,
  History as HistoryIcon,
  LayoutDashboard,
  ListChecks,
  Search,
  ShieldAlert,
  ShieldCheck,
  Trash2,
  UserCircle,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Link, Navigate, NavLink, Outlet, useParams } from "react-router-dom";
import { LoadState, PageHeading, Pager } from "../components/Layout";
import Result from "../components/Result";
import { useSession } from "../context/Session";
import { useRemote } from "../hooks/useRemote";
import { categories, saveFile } from "../services/api";

export function MemberLayout() {
  const { user } = useSession();
  if (!user) return <Navigate to="/login" replace />;
  const links = [
    ["/dashboard", "Dashboard", LayoutDashboard],
    ["/history", "History", HistoryIcon],
    ["/profile", "Profile", UserCircle],
    ...(user.admin ? [["/admin", "Admin", ShieldCheck]] : []),
  ];
  return (
    <div className="shell workspace page">
      <aside className="workspace-sidebar">
        <nav aria-label="Account navigation">
          {links.map(([path, title, Icon]) => (
            <NavLink key={path} to={path}>
              <Icon size={19} /> {title}
            </NavLink>
          ))}
        </nav>
      </aside>
      <div className="workspace-content">
        <Outlet />
      </div>
    </div>
  );
}

function dateLabel(date) {
  return new Intl.DateTimeFormat("en-IN", { dateStyle: "medium" }).format(new Date(date));
}

function Verdict({ value }) {
  return <span className={`pill ${value.toLowerCase()}`}>{value}</span>;
}

function ScanTable({ items, remove }) {
  if (!items.length)
    return (
      <div className="card empty-state">
        <HistoryIcon size={27} />
        <h3>No scans to display</h3>
        <p>Try another filter or run a new scan.</p>
        <Link className="button secondary compact" to="/analyze">
          Open analyzer
        </Link>
      </div>
    );
  return (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            <th>Scan</th>
            <th>Verdict</th>
            <th>Category</th>
            <th>Score</th>
            <th>Date</th>
            {remove && (
              <th>
                <span className="sr-only">Actions</span>
              </th>
            )}
          </tr>
        </thead>
        <tbody>
          {items.map((row) => (
            <tr key={row.id}>
              <td>
                <Link to={`/history/${row.id}`}>{row.text}</Link>
              </td>
              <td>
                <Verdict value={row.verdict} />
              </td>
              <td>{row.category}</td>
              <td>{row.score}</td>
              <td>{dateLabel(row.created)}</td>
              {remove && (
                <td>
                  <button
                    className="icon-button"
                    onClick={() => remove(row.id)}
                    aria-label="Delete scan"
                  >
                    <Trash2 size={17} />
                  </button>
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function Dashboard() {
  const remote = useRemote("/dashboard");
  const data = remote.data;
  return (
    <>
      <PageHeading title="Dashboard">
        Track your private scan activity and recent findings.
      </PageHeading>
      <LoadState {...remote}>
        {data && (
          <>
            <div className="stats-grid">
              {[
                [ListChecks, "Total scans", data.total],
                [ShieldAlert, "Scans flagged", data.dangerous + data.suspicious],
                [ShieldCheck, "Safe scans", data.safe],
                [Gauge, "Most common scam", data.most_common || "—"],
              ].map(([Icon, name, value]) => (
                <article key={name} className="card stat-card">
                  <Icon size={20} />
                  <p>{name}</p>
                  <strong>{value}</strong>
                </article>
              ))}
            </div>
            <div className="result-grid dashboard-charts">
              <article className="card">
                <h3>Scan activity</h3>
                <p>Daily scans, last 30 days</p>
                <ChartFrame>
                  <AreaChart data={data.timeline}>
                    <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                    <XAxis dataKey="date" tickFormatter={(date) => date.slice(5)} minTickGap={26} />
                    <YAxis allowDecimals={false} width={28} />
                    <Tooltip />
                    <Area dataKey="count" stroke="#078b72" fill="#6cf4c4" type="monotone" />
                  </AreaChart>
                </ChartFrame>
              </article>
              <article className="card">
                <h3>Risk score trend</h3>
                <p>Daily average score, last 30 days</p>
                <ChartFrame>
                  <LineChart data={data.timeline}>
                    <CartesianGrid strokeDasharray="3 3" opacity={0.25} />
                    <XAxis dataKey="date" tickFormatter={(date) => date.slice(5)} minTickGap={26} />
                    <YAxis domain={[0, 100]} width={32} />
                    <Tooltip />
                    <Line type="monotone" dataKey="average" stroke="#5279d9" connectNulls />
                  </LineChart>
                </ChartFrame>
              </article>
              <article className="card wide">
                <h3>Scam categories</h3>
                {data.categories.length ? (
                  <ChartFrame>
                    <BarChart data={data.categories} layout="vertical" margin={{ top: 10 }}>
                      <XAxis type="number" allowDecimals={false} />
                      <YAxis dataKey="category" type="category" width={142} />
                      <Tooltip />
                      <Bar dataKey="count" fill="#078b72" radius={5} />
                    </BarChart>
                  </ChartFrame>
                ) : (
                  <p className="muted">Categories appear after your first flagged scan.</p>
                )}
              </article>
            </div>
            <div className="card-title-row recent-heading">
              <h2>Recent scans</h2>
              <Link className="text-button" to="/history">
                View history <ArrowUpRight size={16} />
              </Link>
            </div>
            <ScanTable items={data.recent} />
          </>
        )}
      </LoadState>
    </>
  );
}

function ChartFrame({ children }) {
  return (
    <div className="chart-container">
      <ResponsiveContainer width="100%" height={218}>
        {children}
      </ResponsiveContainer>
    </div>
  );
}

export function History() {
  const [filters, setFilters] = useState({});
  const [offset, setOffset] = useState(0);
  const [revision, setRevision] = useState(0);
  const [confirm, setConfirm] = useState("");
  const [working, setWorking] = useState(false);
  const { api, notify } = useSession();
  const query = new URLSearchParams(
    Object.entries(filters).filter(([, value]) => value),
  ).toString();
  const remote = useRemote(`/history?offset=${offset}&${query}`, revision);

  async function download() {
    try {
      saveFile(await api(`/history/export?${query}`, { raw: true }), "scan-history.csv");
    } catch (error) {
      notify(error.message);
    }
  }

  async function remove() {
    setWorking(true);
    try {
      await api(`/history/${confirm}`, { method: "DELETE" });
      setConfirm("");
      if (offset && remote.data?.items.length === 1) setOffset(offset - 20);
      setRevision((current) => current + 1);
      notify("Scan deleted.");
    } catch (error) {
      notify(error.message);
    } finally {
      setWorking(false);
    }
  }

  return (
    <>
      <PageHeading icon={Activity} tag="Your account" title="Scan history">
        Search, filter or export your saved results.
      </PageHeading>
      <form
        className="card filters"
        onSubmit={(event) => {
          event.preventDefault();
          setOffset(0);
          setFilters(Object.fromEntries(new FormData(event.currentTarget)));
        }}
      >
        <div className="field">
          <label htmlFor="search-scan">Search text</label>
          <input id="search-scan" name="q" maxLength={120} placeholder="Find a scan" />
        </div>
        <div className="field">
          <label htmlFor="filter-verdict">Verdict</label>
          <select id="filter-verdict" name="verdict">
            <option value="">All verdicts</option>
            {["Safe", "Suspicious", "Dangerous"].map((value) => (
              <option key={value}>{value}</option>
            ))}
          </select>
        </div>
        <div className="field">
          <label htmlFor="filter-category">Category</label>
          <select id="filter-category" name="category">
            <option value="">All categories</option>
            {["Safe", ...categories].map((category) => (
              <option key={category}>{category}</option>
            ))}
          </select>
        </div>
        <div className="field">
          <label htmlFor="filter-start">From</label>
          <input id="filter-start" type="date" name="start" />
        </div>
        <div className="field">
          <label htmlFor="filter-end">To</label>
          <input id="filter-end" type="date" name="end" />
        </div>
        <div className="filters-actions">
          <button className="button primary compact">
            <Search size={16} /> Apply filters
          </button>
          <button type="button" className="button secondary compact" onClick={download}>
            <Download size={16} /> Export CSV
          </button>
        </div>
      </form>
      {confirm && (
        <div className="card inline-notice" role="alert">
          <p>Delete this scan and its linked feedback from your history?</p>
          <button className="button secondary compact" disabled={working} onClick={remove}>
            Delete scan
          </button>
          <button className="text-button" disabled={working} onClick={() => setConfirm("")}>
            Cancel
          </button>
        </div>
      )}
      <LoadState {...remote}>
        {remote.data && (
          <>
            <ScanTable items={remote.data.items} remove={setConfirm} />
            <Pager offset={offset} pageSize={20} total={remote.data.total} update={setOffset} />
          </>
        )}
      </LoadState>
    </>
  );
}

export function HistoryDetail() {
  const { id } = useParams();
  const { api, language, notify } = useSession();
  const [revision, setRevision] = useState(0);
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState("");
  const [working, setWorking] = useState(false);
  const [error, setError] = useState("");
  const remote = useRemote(`/history/${id}`, revision);

  async function revise(event) {
    event.preventDefault();
    setWorking(true);
    setError("");
    try {
      await api(`/history/${id}`, { method: "PATCH", body: { text: draft, language } });
      setEditing(false);
      setRevision((value) => value + 1);
      notify("Saved scan updated.");
    } catch (failure) {
      setError(failure.message);
    } finally {
      setWorking(false);
    }
  }

  return (
    <>
      <Link className="text-button no-print" to="/history">
        ← Back to history
      </Link>
      <PageHeading title="Saved scan" />
      <LoadState {...remote}>
        {remote.data && (
          <>
            {editing ? (
              <form className="card ocr-editor no-print" onSubmit={revise}>
                <div className="field">
                  <label htmlFor="edit-saved">Correct the original input</label>
                  <textarea
                    id="edit-saved"
                    rows={4}
                    required
                    value={draft}
                    onChange={(event) => setDraft(event.target.value)}
                    maxLength={remote.data.kind === "url" ? 2048 : 10000}
                  />
                </div>
                <p>
                  Re-running this scan replaces the saved result and clears feedback linked to it.
                </p>
                {error && (
                  <p className="error-panel" role="alert">
                    {error}
                  </p>
                )}
                <div className="button-row">
                  <button className="button primary compact" disabled={working}>
                    Update saved scan
                  </button>
                  <button
                    type="button"
                    className="button secondary compact"
                    disabled={working}
                    onClick={() => setEditing(false)}
                  >
                    Cancel
                  </button>
                </div>
              </form>
            ) : (
              <button
                className="button secondary compact no-print"
                onClick={() => {
                  setDraft(remote.data.text);
                  setEditing(true);
                }}
              >
                Edit and re-run
              </button>
            )}
            <Result
              key={remote.data.created}
              result={{ ...remote.data.result, kind: remote.data.kind, token: remote.data.token }}
            />
          </>
        )}
      </LoadState>
    </>
  );
}
