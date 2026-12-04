import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import axios from "axios";
import { useAuth } from "@clerk/react";
import { toast } from "sonner";
import { Pencil, Trash2, Plus, Eye, Send } from "lucide-react";
import { API, authed } from "@/lib/api";
import { catBySlug, formatDate } from "@/constants/site";
import ArticleForm from "@/pages/ArticleForm";
import UsersPanel from "@/pages/UsersPanel";
import CommentsPanel from "@/pages/CommentsPanel";
import SubscribersPanel from "@/pages/SubscribersPanel";
import NotionPanel from "@/pages/NotionPanel";
import GithubPanel from "@/pages/GithubPanel";
import WishlistPanel from "@/pages/WishlistPanel";

export default function AdminPage() {
  const { getToken } = useAuth();
  const navigate = useNavigate();
  const [role, setRole] = useState(null);
  const [items, setItems] = useState([]);
  const [subs, setSubs] = useState([]);
  const [editing, setEditing] = useState(null);
  const [saving, setSaving] = useState(false);
  const [tab, setTab] = useState("posts");

  const load = useCallback(async () => {
    const cfg = await authed(getToken);
    setItems((await axios.get(`${API}/admin/articles`, cfg)).data);
    setSubs((await axios.get(`${API}/subscribers`, cfg)).data);
  }, [getToken]);

  useEffect(() => {
    (async () => {
      const r = (await axios.get(`${API}/me`, await authed(getToken))).data.role;
      setRole(r);
      if (r === "admin") load();
    })().catch(() => setRole("error"));
  }, [getToken, load]);

  const save = async (data, opts) => {
    setSaving(true);
    try {
      const cfg = await authed(getToken);
      const saved = editing.id
        ? (await axios.put(`${API}/articles/${editing.id}`, data, cfg)).data
        : (await axios.post(`${API}/articles`, data, cfg)).data;
      if (opts?.preview) return navigate(`/admin/preview/${saved.id}`);
      toast.success(data.status === "draft" ? "Draft saved ✎" : editing.id && editing.status !== "draft" ? "Post updated" : "Post published ♡");
      setEditing(null);
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || "Could not save the post");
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

  const getFull = async (a) => (await axios.get(`${API}/admin/articles/${a.id}`, await authed(getToken))).data;
  const edit = async (a) => setEditing(await getFull(a));
  const publishNow = async (a) => {
    const full = await getFull(a);
    try {
      await axios.put(`${API}/articles/${a.id}`, { ...full, status: "published" }, await authed(getToken));
    } catch (e) {
      return toast.error(e.response?.data?.detail || "Could not publish");
    }
    toast.success("Post published ♡");
    load();
  };
  const drafts = items.filter((a) => a.status === "draft").length;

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
        <div className="stat"><b data-testid="stat-posts">{items.length - drafts}</b><span>Published</span></div>
        <div className="stat"><b data-testid="stat-drafts">{drafts}</b><span>Drafts</span></div>
        <div className="stat"><b data-testid="stat-subscribers">{subs.length}</b><span>Subscribers</span></div>
      </div>
      <div className="tabs">
        {["posts", "wishlist", "notion", "github", "comments", "subscribers", "users"].map((t) => (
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
                <p className="meta">
                  {a.status === "draft" && <span className="draft-badge" data-testid={`draft-badge-${a.slug}`}>Draft</span>}
                  {catBySlug(a.category)?.name} · {a.status === "draft" ? `last edited ${formatDate(a.updated_at)}` : formatDate(a.created_at)}
                </p>
              </div>
              {a.status === "draft"
                ? <>
                    <Link to={`/admin/preview/${a.id}`} className="icon-btn" data-testid={`admin-preview-btn-${a.slug}`}><Eye size={15} /> Preview</Link>
                    <button className="icon-btn" onClick={() => publishNow(a)} data-testid={`admin-publish-btn-${a.slug}`}><Send size={15} /> Publish</button>
                  </>
                : <Link to={`/post/${a.slug}`} className="icon-btn" data-testid={`admin-view-btn-${a.slug}`}><Eye size={15} /></Link>}
              <button className="icon-btn" onClick={() => edit(a)} data-testid={`admin-edit-btn-${a.slug}`}><Pencil size={15} /></button>
              <button className="icon-btn danger" onClick={() => remove(a)} data-testid={`admin-delete-btn-${a.slug}`}><Trash2 size={15} /></button>
            </div>
          ))}
        </div>
      )}
      {tab === "subscribers" && <SubscribersPanel subs={subs} />}
      {tab === "wishlist" && <WishlistPanel />}
      {tab === "notion" && <NotionPanel onSynced={load} />}
      {tab === "github" && <GithubPanel onSynced={load} />}
      {tab === "comments" && <CommentsPanel />}
      {tab === "users" && <UsersPanel />}
    </main>
  );
}
