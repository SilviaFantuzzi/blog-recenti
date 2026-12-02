import { useEffect, useState } from "react";
import axios from "axios";
import { toast } from "sonner";
import { API } from "@/lib/api";
import { formatDate } from "@/constants/site";

export default function Comments({ slug }) {
  const [list, setList] = useState([]);
  const [name, setName] = useState("");
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => { axios.get(`${API}/articles/${slug}/comments`).then((r) => setList(r.data)); }, [slug]);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      await axios.post(`${API}/articles/${slug}/comments`, { name, text });
      toast.success("Thank you! Your comment will appear once approved ♡");
      setText("");
    } catch {
      toast.error("Could not send your comment");
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="comments" data-testid="comments-section">
      <h2 className="script-title">✦ Comments ({list.length}) ✦</h2>
      {list.length === 0 && <p className="muted" data-testid="no-comments-msg">No comments yet. Be the first to share a thought ♡</p>}
      {list.map((c) => (
        <div className="comment" key={c.id} data-testid={`comment-${c.id}`}>
          <p className="comment-head"><b>{c.name}</b> <span className="meta">· {formatDate(c.created_at)}</span></p>
          <p className="comment-text">{c.text}</p>
        </div>
      ))}
      <form className="comment-form" onSubmit={submit} data-testid="comment-form">
        <input required maxLength={60} value={name} onChange={(e) => setName(e.target.value)} placeholder="Your name" data-testid="comment-name-input" />
        <textarea required maxLength={2000} rows={4} value={text} onChange={(e) => setText(e.target.value)} placeholder="Leave a comment…" data-testid="comment-text-input" />
        <button className="pill-btn" disabled={busy} data-testid="comment-submit-btn">{busy ? "Sending…" : "Post comment"}</button>
      </form>
    </section>
  );
}
