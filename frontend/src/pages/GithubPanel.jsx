import { useEffect, useState } from "react";
import axios from "axios";
import { useAuth } from "@clerk/react";
import { toast } from "sonner";
import { RefreshCw, Github } from "lucide-react";
import { API, authed } from "@/lib/api";
import { formatDate } from "@/constants/site";

export default function GithubPanel({ onSynced }) {
  const { getToken } = useAuth();
  const [st, setSt] = useState(null);
  const [busy, setBusy] = useState(false);
  const load = async () => setSt((await axios.get(`${API}/github/status`, await authed(getToken))).data);
  useEffect(() => { load(); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const sync = async () => {
    setBusy(true);
    try {
      const r = (await axios.post(`${API}/github/sync`, {}, await authed(getToken))).data;
      toast.success(`Synced from GitHub: ${r.created} new, ${r.updated} updated`);
      onSynced?.();
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail?.slice(0, 160) || "Could not read the GitHub repository");
    } finally {
      setBusy(false);
    }
  };

  if (!st) return <p className="muted">Loading…</p>;
  return (
    <div className="notion-panel" data-testid="admin-github-panel">
      <h3 className="about-sub">Write your posts on GitHub ☾</h3>
      <ol className="notion-steps">
        <li>Open the <b>content/articles</b> folder of <b>{st.repo}</b> on GitHub.</li>
        <li>Add a new <b>.md</b> file (copy <b>_TEMPLATE.md</b>) or edit an existing one with the pencil ✎, then <b>Commit changes</b>.</li>
        <li>Come back here and click <b>Sync from GitHub</b>.</li>
      </ol>
      <div className="subs-actions">
        <a href={st.url} target="_blank" rel="noreferrer" className="icon-btn" data-testid="github-open-link"><Github size={15} /> Open articles on GitHub</a>
        <button className="pill-btn small" onClick={sync} disabled={busy} data-testid="github-sync-btn">
          <RefreshCw size={14} className={busy ? "spin" : ""} /> {busy ? "Syncing…" : "Sync from GitHub"}
        </button>
      </div>
      {st.last_sync && (
        <p className="meta" data-testid="github-last-sync">Last sync: {formatDate(st.last_sync)} · {st.last_result?.created || 0} new, {st.last_result?.updated || 0} updated</p>
      )}
      <p className="meta">Tip: posts linked to GitHub are replaced by the GitHub version when their file changes.</p>
    </div>
  );
}
