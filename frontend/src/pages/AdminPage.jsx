import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import axios from "axios";
import { useAuth } from "@clerk/react";
import { toast } from "sonner";
import { Pencil, Trash2, Plus, Eye } from "lucide-react";
import { API, authed, fetchArticle, fetchArticles } from "@/lib/api";
import { catBySlug, formatDate } from "@/constants/site";
import ArticleForm from "@/pages/ArticleForm";
import UsersPanel from "@/pages/UsersPanel";
import CommentsPanel from "@/pages/CommentsPanel";

export default function AdminPage() {
  const { getToken } = useAuth();
  const [role, setRole] = useState(null);
  const [items, setItems] = useState([]);
  const [subs, setSubs] = useState([]);
  const [editing, setEditing] = useState(null);
  const [saving, setSaving] = useState(false);
  const [tab, setTab] = useState("posts");

  const load = useCallback(async () => {
    setItems((await fetchArticles({ limit: 100 })).items);
    setSubs((await axios.get(`${API}/subscribers`, await authed(getToken))).data);
  }, [getToken]);

  useEffect(() => {
    (async () => {
      const r = (await axios.get(`${API}/me`, await authed(getToken))).data.role;
      setRole(r);
      if (r === "admin") load();
    })().catch(() => setRole("error"));
  }, [getToken, load]);

  const save = async (data) => {
    setSaving(true);
    try {
      const cfg = await authed(getToken);
      if (editing.id) await axios.put(`${API}/articles/${editing.id}`, data, cfg);
      else await axios.post(`${API}/articles`, data, cfg);
      toast.success(editing.id ? "Post updated" : "Post published ♡");
      setEditing(null);
      load();
    } catch {
      toast.error("Could not save the post");
    } finally {
      setSaving(false);
    }
  };

  const remove = async (a) => {
    if (!window.confirm(`Delete "${a.title}"?`)) return;
    await axios.delete(`${API}/articles/${a.id}`, await authed(getToken));
    toast.success("Post deleted");
    load();
  };

  const edit = async (a) => setEditing(await fetchArticle(a.slug));

  if (role === null) return <main className="wrap section muted">Loading…</main>;
  if (role !== "admin") return (
    <main className="wrap section center" data-testid="admin-no-access">
      <h1 className="serif-title">Reader account ☾</h1>
      <p className="muted">You are signed in, but only the site author can write posts.</p>
    </main>
  );
  if (editing) return <main className="wrap narrow section"><ArticleForm initial={editing.id ? editing : null} onSave={save} onCancel={() => setEditing(null)} saving={saving} /></main>;

  return (
    <main className="wrap section" data-testid="admin-dashboard-container">
      <div className="admin-head">
        <div>
          <p className="eyebrow">Dashboard</p>
          <h1 className="serif-title big">Your archive ☾</h1>
        </div>
        <button className="pill-btn" onClick={() => setEditing({})} data-testid="admin-create-article-btn"><Plus size={16} /> New post</button>
      </div>
      <div className="stats">
        <div className="stat"><b data-testid="stat-posts">{items.length}</b><span>Posts</span></div>
        <div className="stat"><b data-testid="stat-subscribers">{subs.length}</b><span>Subscribers</span></div>
      </div>
      <div className="tabs">
        {["posts", "comments", "subscribers", "users"].map((t) => (
          <button key={t} className={tab === t ? "active" : ""} onClick={() => setTab(t)} data-testid={`admin-tab-${t}`}>{t}</button>
        ))}
      </div>
      {tab === "posts" && (
        <div className="admin-table" data-testid="admin-article-table">
          {items.map((a) => (
            <div className="admin-row" key={a.id} data-testid={`admin-row-${a.slug}`}>
              <img src={a.cover_image} alt="" />
              <div className="admin-row-main">
                <p className="admin-row-title" dangerouslySetInnerHTML={{ __html: a.title }} />
                <p className="meta">{catBySlug(a.category)?.name} · {formatDate(a.created_at)}</p>
              </div>
              <Link to={`/post/${a.slug}`} className="icon-btn" data-testid={`admin-view-btn-${a.slug}`}><Eye size={15} /></Link>
              <button className="icon-btn" onClick={() => edit(a)} data-testid={`admin-edit-btn-${a.slug}`}><Pencil size={15} /></button>
              <button className="icon-btn danger" onClick={() => remove(a)} data-testid={`admin-delete-btn-${a.slug}`}><Trash2 size={15} /></button>
            </div>
          ))}
        </div>
      )}
      {tab === "subscribers" && (
        <div className="admin-table" data-testid="admin-subscribers-list">
          {subs.length === 0 && <p className="muted">No subscribers yet.</p>}
          {subs.map((s) => <div className="admin-row" key={s.email}><span>{s.email}</span><span className="meta">{formatDate(s.created_at)}</span></div>)}
        </div>
      )}
      {tab === "comments" && <CommentsPanel />}
      {tab === "users" && <UsersPanel />}
    </main>
  );
}
