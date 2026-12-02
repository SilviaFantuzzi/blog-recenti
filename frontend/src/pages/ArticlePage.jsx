import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Link2 } from "lucide-react";
import { toast } from "sonner";
import { fetchArticle, fetchArticles } from "@/lib/api";
import { catBySlug, formatDate } from "@/constants/site";
import ArticleCard from "@/components/ArticleCard";
import Comments from "@/components/Comments";

export default function ArticlePage() {
  const { slug } = useParams();
  const [art, setArt] = useState(null);
  const [missing, setMissing] = useState(false);
  const [related, setRelated] = useState([]);

  useEffect(() => {
    setArt(null); setMissing(false);
    window.scrollTo(0, 0);
    fetchArticle(slug).then((a) => {
      setArt(a);
      fetchArticles({ category: a.category, limit: 4 }).then((d) => setRelated(d.items.filter((x) => x.id !== a.id).slice(0, 3)));
    }).catch(() => setMissing(true));
  }, [slug]);

  if (missing) return <main className="wrap section center" data-testid="article-not-found"><h1 className="serif-title">Post not found</h1><Link to="/" className="read-more">← Back home</Link></main>;
  if (!art) return <main className="wrap section center muted">Loading…</main>;
  const cat = catBySlug(art.category);
  const copy = () => { navigator.clipboard?.writeText(window.location.href); toast.success("Link copied ♡"); };

  return (
    <main data-testid="article-detail-container">
      <article className="wrap narrow section fade-up">
        {cat && <Link to={cat.path} className="eyebrow" data-testid="article-detail-category">{cat.name}</Link>}
        <h1 className="article-title" data-testid="article-detail-title" dangerouslySetInnerHTML={{ __html: art.title }} />
        <div className="article-meta">
          <span className="meta">{formatDate(art.created_at)} · by {art.author} · {art.reading_time} min read</span>
          <button className="icon-btn" onClick={copy} data-testid="article-share-btn"><Link2 size={15} /> Copy link</button>
        </div>
        {art.cover_image && !art.content.includes(art.cover_image.split("?")[0]) && (
          <img src={art.cover_image} alt="" className="article-cover" data-testid="article-cover" />
        )}
        <div className="prose-moon" data-testid="article-detail-content" dangerouslySetInnerHTML={{ __html: art.content }} />
        <Comments slug={art.slug} />
      </article>
      {related.length > 0 && (
        <section className="wrap section" data-testid="related-articles-section">
          <h2 className="script-title center">✦ More from {cat?.name} ✦</h2>
          <div className="post-grid">{related.map((a, i) => <ArticleCard key={a.id} article={a} index={i} />)}</div>
        </section>
      )}
    </main>
  );
}
