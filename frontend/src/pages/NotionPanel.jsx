import { useEffect, useState } from "react";
import axios from "axios";
import { useAuth } from "@clerk/react";
import { toast } from "sonner";
import { RefreshCw, ExternalLink, BookOpen } from "lucide-react";
import { API, authed } from "@/lib/api";
import { formatDate } from "@/constants/site";

export default function NotionPanel({ onSynced }) {
  const { getToken } = useAuth();
  const [st, setSt] = useState(null);
  const [busy, setBusy] = useState("");

  const load = async () => setSt((await axios.get(`${API}/notion/status`, await authed(getToken))).data);
  useEffect(() => { load(); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const run = async (kind) => {
    setBusy(kind);
    try {
      const cfg = await authed(getToken);
      if (kind === "setup") {
        const r = (await axios.post(`${API}/notion/setup`, { site_url: window.location.origin }, cfg)).data;
        toast.success(`Notion is ready ♡ ${r.exported} posts copied to Notion`);
      } else {
        const r = (await axios.post(`${API}/notion/sync`, {}, cfg)).data;
        toast.success(`Synced: ${r.created} new, ${r.updated} updated`);
        onSynced?.();
      }
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail?.slice(0, 160) || "Something went wrong with Notion");
    } finally {
      setBusy("");
    }
  };

  if (!st) return <p className="muted">Loading…</p>;
  if (!st.available) return <p className="muted" data-testid="notion-unavailable">Notion is not connected to this site yet.</p>;

  return (
    <div className="notion-panel" data-testid="admin-notion-panel">
      {!st.connected ? (
        <>
          <h3 className="about-sub">Write your posts in Notion ☾</h3>
          <p className="muted">This creates a page called “Moonlit Archive ☾ Blog” in your Notion with an <b>Articles</b> table, and copies all your current posts there.</p>
          <button className="pill-btn" onClick={() => run("setup")} disabled={!!busy} data-testid="notion-setup-btn">
            <BookOpen size={16} /> {busy ? "Copying your blog to Notion…" : "Copy my blog to Notion"}
          </button>
        </>
      ) : (
        <>
          <h3 className="about-sub">Your blog lives in Notion too ♡</h3>
          <ol className="notion-steps">
            <li>Open the <b>Articles</b> table in Notion and add a new row (or edit an existing one).</li>
            <li>Fill <b>Name</b> (title), <b>Category</b>, <b>Excerpt</b>; add a page cover image; write the post inside the page.</li>
            <li>Set <b>Status</b> to <b>Published</b> (or leave <b>Draft</b>), then click <b>Sync from Notion</b> here.</li>
          </ol>
          <div className="subs-actions">
            {st.page_url && <a href={st.page_url} target="_blank" rel="noreferrer" className="icon-btn" data-testid="notion-open-link"><ExternalLink size={15} /> Open in Notion</a>}
            <button className="icon-btn" onClick={() => run("setup")} disabled={!!busy} data-testid="notion-export-btn">Copy new site posts to Notion</button>
            <button className="pill-btn small" onClick={() => run("sync")} disabled={!!busy} data-testid="notion-sync-btn">
              <RefreshCw size={14} className={busy === "sync" ? "spin" : ""} /> {busy === "sync" ? "Syncing…" : "Sync from Notion"}
            </button>
          </div>
          {st.last_sync && (
            <p className="meta" data-testid="notion-last-sync">Last sync: {formatDate(st.last_sync)} {new Date(st.last_sync).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })} · {st.last_result?.created || 0} new, {st.last_result?.updated || 0} updated</p>
          )}
          <p className="meta">Tip: posts linked to Notion are overwritten by the Notion version at each sync, so edit them in Notion.</p>
        </>
      )}
    </div>
  );
}
