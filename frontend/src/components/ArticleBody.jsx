import { Link } from "react-router-dom";
import { Link2 } from "lucide-react";
import { toast } from "sonner";
import { catBySlug, formatDate } from "@/constants/site";

export default function ArticleBody({ art, preview = false }) {
  const cat = catBySlug(art.category);
  const copy = () => { navigator.clipboard?.writeText(window.location.href); toast.success("Link copied ♡"); };
  const date = preview ? new Date().toISOString() : art.created_at;
  return (
    <>
      {cat && <Link to={cat.path} className="eyebrow" data-testid="article-detail-category">{cat.name}</Link>}
      <h1 className="article-title" data-testid="article-detail-title" dangerouslySetInnerHTML={{ __html: art.title }} />
      <div className="article-meta">
        <span className="meta">{formatDate(date)} · by {art.author} · {art.reading_time} min read</span>
        {!preview && <button className="icon-btn" onClick={copy} data-testid="article-share-btn"><Link2 size={15} /> Copy link</button>}
      </div>
      {art.cover_image && !art.content.includes(art.cover_image.split("?")[0]) && (
        <img src={art.cover_image} alt="" className="article-cover" data-testid="article-cover" />
      )}
      <div className="prose-moon" data-testid="article-detail-content" dangerouslySetInnerHTML={{ __html: art.content }} />
    </>
  );
}
