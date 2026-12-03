import { Link } from "react-router-dom";
import { catBySlug, formatDate } from "@/constants/site";

export default function ArticleBody({ art, preview = false }) {
  const cat = catBySlug(art.category);
  const date = preview ? new Date().toISOString() : art.created_at;
  return (
    <>
      {cat && <Link to={cat.path} className="eyebrow" data-testid="article-detail-category">{cat.name}</Link>}
      <h1 className="article-title" data-testid="article-detail-title" dangerouslySetInnerHTML={{ __html: art.title }} />
      <div className="article-meta">
        <span className="meta">{formatDate(date)} · by {art.author} · {art.reading_time} min read</span>
      </div>
      {art.cover_image && !art.content.includes(art.cover_image.split("?")[0]) && (
        <img src={art.cover_image} alt="" className="article-cover" data-testid="article-cover" />
      )}
      <div className="prose-moon" data-testid="article-detail-content" dangerouslySetInnerHTML={{ __html: art.content }} />
    </>
  );
}
