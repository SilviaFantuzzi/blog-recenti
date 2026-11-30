import { Link } from "react-router-dom";
import { catBySlug, formatDate } from "@/constants/site";

const strip = (s) => (s || "").replace(/<[^>]+>/g, "").replace(/&[a-z#0-9]+;/gi, " ");

export default function ArticleCard({ article, index = 0 }) {
  const cat = catBySlug(article.category);
  return (
    <article className="post-card fade-up" style={{ animationDelay: `${index * 90}ms` }} data-testid={`article-card-${article.slug}`}>
      <Link to={`/post/${article.slug}`} className="post-card-img" data-testid={`article-card-link-${article.slug}`}>
        <img src={article.cover_image} alt={article.title} loading="lazy" />
      </Link>
      <div className="post-card-body">
        {cat && <Link to={cat.path} className="eyebrow">{cat.name}</Link>}
        <Link to={`/post/${article.slug}`}>
          <h3 className="post-card-title" data-testid={`article-card-title-${article.slug}`}>{strip(article.title)}</h3>
        </Link>
        <p className="meta">{formatDate(article.created_at)} · by {article.author} · {article.reading_time} min read</p>
        <p className="post-card-excerpt">{strip(article.excerpt)}</p>
        <Link to={`/post/${article.slug}`} className="read-more">Continue reading →</Link>
      </div>
    </article>
  );
}
