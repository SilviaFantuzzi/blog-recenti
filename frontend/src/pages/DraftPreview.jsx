import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import axios from "axios";
import { useAuth } from "@clerk/react";
import { toast } from "sonner";
import { ArrowLeft, Send } from "lucide-react";
import { API, authed } from "@/lib/api";
import ArticleBody from "@/components/ArticleBody";
import ArticleCard from "@/components/ArticleCard";

export default function DraftPreview() {
  const { id } = useParams();
  const { getToken } = useAuth();
  const navigate = useNavigate();
  const [art, setArt] = useState(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    window.scrollTo(0, 0);
    (async () => setArt((await axios.get(`${API}/admin/articles/${id}`, await authed(getToken))).data))().catch(() => setError(true));
  }, [id, getToken]);

  const publish = async () => {
    try {
      await axios.put(`${API}/articles/${id}`, { ...art, status: "published" }, await authed(getToken));
      toast.success("Post published ♡");
      navigate("/admin");
    } catch (e) {
      toast.error(e.response?.data?.detail || "Could not publish");
    }
  };

  if (error) return <main className="wrap section center" data-testid="preview-error"><h1 className="serif-title">Preview not available</h1><Link to="/admin" className="read-more">← Back to dashboard</Link></main>;
  if (!art) return <main className="wrap section center muted">Loading…</main>;
  const isDraft = art.status === "draft";

  return (
    <main data-testid="draft-preview-page">
      <div className="preview-bar" data-testid="preview-bar">
        <div className="wrap preview-bar-inner">
          <span><b>{isDraft ? "Draft preview" : "Preview"}</b> — this is exactly how readers will see it{isDraft ? " once published" : ""}.</span>
          <div className="preview-actions">
            <Link to="/admin" className="icon-btn" data-testid="preview-back-btn"><ArrowLeft size={15} /> Dashboard</Link>
            {isDraft && <button className="pill-btn small" onClick={publish} data-testid="preview-publish-btn"><Send size={14} /> Publish now</button>}
          </div>
        </div>
      </div>
      <article className="wrap narrow section fade-up">
        <ArticleBody art={art} preview />
      </article>
      <section className="wrap section narrow" data-testid="preview-card-section">
        <h2 className="script-title center">✦ How it looks in the homepage ✦</h2>
        <div className="preview-card"><ArticleCard article={{ ...art, created_at: new Date().toISOString() }} /></div>
      </section>
    </main>
  );
}
