import { useEffect, useState } from "react";
import axios from "axios";
import { useAuth } from "@clerk/react";
import { toast } from "sonner";
import { Check, X } from "lucide-react";
import { Link } from "react-router-dom";
import { API, authed } from "@/lib/api";
import { formatDate } from "@/constants/site";

export default function CommentsPanel({ onChange }) {
  const { getToken } = useAuth();
  const [status, setStatus] = useState("pending");
  const [list, setList] = useState([]);
  const load = async () => setList((await axios.get(`${API}/comments`, { params: { status }, ...(await authed(getToken)) })).data);
  useEffect(() => { load(); }, [status]); // eslint-disable-line react-hooks/exhaustive-deps

  const act = async (id, s) => {
    await axios.patch(`${API}/comments/${id}`, { status: s }, await authed(getToken));
    toast.success(s === "approved" ? "Comment approved" : "Comment rejected");
    load();
    onChange?.();
  };

  return (
    <div data-testid="admin-comments-panel">
      <div className="tabs small">
        {["pending", "approved", "rejected"].map((s) => (
          <button key={s} className={status === s ? "active" : ""} onClick={() => setStatus(s)} data-testid={`comments-filter-${s}`}>{s}</button>
        ))}
      </div>
      <div className="admin-table">
        {list.length === 0 && <p className="muted" style={{ padding: "14px 0" }}>No {status} comments.</p>}
        {list.map((c) => (
          <div className="admin-row" key={c.id} data-testid={`admin-comment-${c.id}`}>
            <div className="admin-row-main">
              <p><b>{c.name}</b> <span className="meta">on <Link to={`/post/${c.article_slug}`} className="read-more">{c.article_title.replace(/<[^>]+>|&[a-z#0-9]+;/gi, " ")}</Link> · {formatDate(c.created_at)}</span></p>
              <p className="comment-text">{c.text}</p>
            </div>
            {status !== "approved" && <button className="icon-btn" onClick={() => act(c.id, "approved")} data-testid={`comment-approve-btn-${c.id}`}><Check size={15} /> Approve</button>}
            {status !== "rejected" && <button className="icon-btn danger" onClick={() => act(c.id, "rejected")} data-testid={`comment-reject-btn-${c.id}`}><X size={15} /> Reject</button>}
          </div>
        ))}
      </div>
    </div>
  );
}
