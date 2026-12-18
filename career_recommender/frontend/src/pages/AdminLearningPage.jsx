import { useEffect, useState } from "react";
import { AlertCircle, CheckCircle2, ExternalLink, Lock, RefreshCw, Save, Trash2 } from "lucide-react";
import client, { getApiErrorMessage } from "../api/client";

const EMPTY_FORM = { family: "backend", kind: "course", name: "", provider: "", url: "" };

const FAMILIES = [
  "frontend", "backend", "full_stack", "data", "ai_ml", "data_engineering", "cloud", "security",
  "qa", "mobile", "systems", "product_support", "marketing", "finance", "vlsi", "embedded_hardware",
  "telecom", "semiconductor_fab", "electrical", "mechanical", "civil", "generic",
];

function StatusChip({ status }) {
  if (!status) return <span className="muted-chip bg-slate-100 text-slate-600">not checked</span>;
  const tone =
    status === "ok"
      ? "bg-emerald-50 text-emerald-700"
      : status === "dead"
        ? "bg-rose-50 text-rose-700"
        : "bg-amber-50 text-amber-700";
  return <span className={`muted-chip ${tone}`}>{status}</span>;
}

export default function AdminLearningPage() {
  const [password, setPassword] = useState("");
  const [items, setItems] = useState([]);
  const [boards, setBoards] = useState([]);
  const [form, setForm] = useState(EMPTY_FORM);
  const [editing, setEditing] = useState(null);
  const [status, setStatus] = useState("idle");
  const [message, setMessage] = useState("");

  const load = async (adminPassword = password) => {
    if (!adminPassword) {
      setStatus("error");
      setMessage("Enter the admin password first.");
      return;
    }
    setStatus("loading");
    try {
      const [learning, boardList] = await Promise.all([
        client.post("/admin/learning/list", { admin_password: adminPassword }),
        client.post("/admin/boards/list", { admin_password: adminPassword }),
      ]);
      setItems(learning.data.items || []);
      setBoards(boardList.data.boards || []);
      setStatus("success");
      setMessage(`${learning.data.items?.length || 0} courses and certificates, ${boardList.data.boards?.length || 0} job boards.`);
    } catch (error) {
      setStatus("error");
      setMessage(getApiErrorMessage(error, "Could not load the catalogue."));
    }
  };

  useEffect(() => {
    if (password) load(password);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const save = async (event) => {
    event.preventDefault();
    setStatus("loading");
    try {
      if (editing) {
        await client.patch(`/admin/learning/${editing}`, { admin_password: password, ...form });
        setMessage("Saved.");
      } else {
        await client.post("/admin/learning", { admin_password: password, ...form });
        setMessage("Added.");
      }
      setForm(EMPTY_FORM);
      setEditing(null);
      await load();
    } catch (error) {
      setStatus("error");
      setMessage(getApiErrorMessage(error, "Could not save that item."));
    }
  };

  const startEdit = (item) => {
    setEditing(item.id);
    setForm({ family: item.family, kind: item.kind, name: item.name, provider: item.provider || "", url: item.url });
  };

  const retire = async (item) => {
    await client.patch(`/admin/learning/${item.id}`, { admin_password: password, enabled: !item.enabled });
    await load();
  };

  const remove = async (item) => {
    await client.delete(`/admin/learning/${item.id}`, { params: { admin_password: password } });
    await load();
  };

  const syncFeeds = async () => {
    setStatus("loading");
    setMessage("Pulling the free course feeds (Microsoft Learn, fru.dev, freeCodeCamp).");
    try {
      const response = await client.post("/admin/courses/sync", { admin_password: password });
      setMessage(`Feeds: ${JSON.stringify(response.data.sources || {})} - added ${response.data.added}, skipped ${response.data.skipped} already known.`);
      await load();
    } catch (error) {
      setStatus("error");
      setMessage(getApiErrorMessage(error, "The course feeds could not be read."));
    }
  };

  const runHealthCheck = async () => {
    setStatus("loading");
    setMessage("Checking every link. This takes a minute.");
    try {
      const response = await client.post("/admin/learning/health-check", { admin_password: password });
      setMessage(
        `Checked ${response.data.checked}: ${response.data.ok} ok, ${response.data.dead} dead (dropped), ${response.data.blocked} blocked, ${response.data.error} errors.`
      );
      await load();
    } catch (error) {
      setStatus("error");
      setMessage(getApiErrorMessage(error, "The link check could not finish."));
    }
  };

  const toggleBoard = async (board) => {
    await client.post(`/admin/boards/${board.id}/toggle`, { admin_password: password, enabled: !board.enabled });
    await load();
  };

  return (
    <div className="mx-auto max-w-6xl px-4 py-10">
      <div className="rounded-[28px] border border-slate-200 bg-white p-6 shadow-[0_18px_40px_rgba(17,17,17,0.06)]">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-full bg-slate-900">
            <Lock className="h-5 w-5 text-white" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-slate-950">Courses, certificates and job boards</h1>
            <p className="text-sm text-slate-500">
              Same admin password as System Configuration. Nothing here needs a code change or a deploy.
            </p>
          </div>
        </div>

        <div className="mt-5 flex flex-wrap items-end gap-3">
          <label className="text-sm font-semibold text-slate-700">
            Admin password
            <input
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              className="mt-1 block w-64 rounded-xl border border-slate-300 px-3 py-2 text-sm"
              placeholder="Admin password"
            />
          </label>
          <button
            type="button"
            onClick={() => load()}
            className="inline-flex items-center gap-2 rounded-xl bg-slate-900 px-4 py-2 text-sm font-semibold text-white"
          >
            <RefreshCw className="h-4 w-4" /> Load
          </button>
          <button
            type="button"
            onClick={syncFeeds}
            className="inline-flex items-center gap-2 rounded-xl border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700"
          >
            Sync course feeds
          </button>
          <button
            type="button"
            onClick={runHealthCheck}
            className="inline-flex items-center gap-2 rounded-xl border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700"
          >
            Check every link now
          </button>
        </div>

        {message ? (
          <p className={`mt-4 flex items-center gap-2 text-sm font-semibold ${status === "error" ? "text-rose-600" : "text-emerald-700"}`}>
            {status === "error" ? <AlertCircle className="h-4 w-4" /> : <CheckCircle2 className="h-4 w-4" />}
            {message}
          </p>
        ) : null}

        <form onSubmit={save} className="mt-6 grid gap-3 rounded-2xl border border-slate-200 bg-slate-50 p-4 md:grid-cols-6">
          <select
            value={form.family}
            onChange={(event) => setForm({ ...form, family: event.target.value })}
            className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
          >
            {FAMILIES.map((family) => (
              <option key={family} value={family}>{family}</option>
            ))}
          </select>
          <select
            value={form.kind}
            onChange={(event) => setForm({ ...form, kind: event.target.value })}
            className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="course">course</option>
            <option value="certificate">certificate</option>
          </select>
          <input
            value={form.name}
            onChange={(event) => setForm({ ...form, name: event.target.value })}
            placeholder="Name"
            className="rounded-xl border border-slate-300 px-3 py-2 text-sm md:col-span-2"
          />
          <input
            value={form.provider}
            onChange={(event) => setForm({ ...form, provider: event.target.value })}
            placeholder="Provider / issuer"
            className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            value={form.url}
            onChange={(event) => setForm({ ...form, url: event.target.value })}
            placeholder="https://..."
            className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
          />
          <button
            type="submit"
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-coral px-4 py-2 text-sm font-semibold text-white md:col-span-1"
          >
            <Save className="h-4 w-4" /> {editing ? "Save" : "Add"}
          </button>
        </form>

        <div className="mt-6 overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="text-xs uppercase tracking-wide text-slate-500">
              <tr>
                <th className="py-2">Family</th>
                <th className="py-2">Kind</th>
                <th className="py-2">Name</th>
                <th className="py-2">Provider</th>
                <th className="py-2">Source</th>
                <th className="py-2">Link</th>
                <th className="py-2">Status</th>
                <th className="py-2" />
              </tr>
            </thead>
            <tbody>
              {items.map((item) => (
                <tr key={item.id} className={item.enabled ? "" : "opacity-50"}>
                  <td className="py-2 pr-3 text-slate-600">{item.family}</td>
                  <td className="py-2 pr-3 text-slate-600">{item.kind}</td>
                  <td className="py-2 pr-3 font-medium text-slate-900">{item.name}</td>
                  <td className="py-2 pr-3 text-slate-600">{item.provider}</td>
                  <td className="py-2 pr-3 text-slate-500">{item.source || "curated"}</td>
                  <td className="py-2 pr-3">
                    <a href={item.url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-slate-700 underline">
                      open <ExternalLink className="h-3 w-3" />
                    </a>
                  </td>
                  <td className="py-2 pr-3"><StatusChip status={item.last_status} /></td>
                  <td className="py-2 text-right">
                    <button type="button" onClick={() => startEdit(item)} className="mr-2 text-xs font-semibold text-slate-700 underline">edit</button>
                    <button type="button" onClick={() => retire(item)} className="mr-2 text-xs font-semibold text-slate-700 underline">
                      {item.enabled ? "retire" : "restore"}
                    </button>
                    <button type="button" onClick={() => remove(item)} className="text-xs font-semibold text-rose-600 underline">
                      <Trash2 className="inline h-3 w-3" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="mt-10">
          <h2 className="text-lg font-bold text-slate-950">Job boards</h2>
          <p className="text-sm text-slate-500">
            The refresh reads every enabled board. A board that stops answering is flagged and skipped for a while, then
            retried.
          </p>
          <div className="mt-3 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="text-xs uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="py-2">Company</th>
                  <th className="py-2">Platform</th>
                  <th className="py-2">Last check</th>
                  <th className="py-2">Openings</th>
                  <th className="py-2">Status</th>
                  <th className="py-2" />
                </tr>
              </thead>
              <tbody>
                {boards.map((board) => (
                  <tr key={board.id} className={board.enabled ? "" : "opacity-50"}>
                    <td className="py-2 pr-3 font-medium text-slate-900">{board.company}</td>
                    <td className="py-2 pr-3 text-slate-600">{board.platform}</td>
                    <td className="py-2 pr-3 text-slate-600">{board.last_checked_at ? new Date(board.last_checked_at).toLocaleString() : "not yet"}</td>
                    <td className="py-2 pr-3 text-slate-600">{board.last_count}</td>
                    <td className="py-2 pr-3"><StatusChip status={board.last_status} /></td>
                    <td className="py-2 text-right">
                      <button type="button" onClick={() => toggleBoard(board)} className="text-xs font-semibold text-slate-700 underline">
                        {board.enabled ? "pause" : "resume"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
