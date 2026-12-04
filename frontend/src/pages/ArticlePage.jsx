import { useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { fetchArticle, fetchArticles } from "@/lib/api";
import { catBySlug } from "@/constants/site";
import ArticleCard from "@/components/ArticleCard";
import ArticleBody from "@/components/ArticleBody";
import Comments from "@/components/Comments";
import ShareButtons from "@/components/ShareButtons";
import ReadingProgress from "@/components/ReadingProgress";
import TravelGallery from "@/components/TravelGallery";
import ItineraryMap from "@/components/ItineraryMap";
import axios from "axios";
import { API } from "@/lib/api";

export default function ArticlePage() {
  const { slug } = useParams();
  const [art, setArt] = useState(null);
  const [missing, setMissing] = useState(false);
  const [related, setRelated] = useState([]);
  const bodyRef = useRef(null);
  const [photos, setPhotos] = useState([]);

  useEffect(() => {
    setArt(null); setMissing(false);
    window.scrollTo(0, 0);
    fetchArticle(slug).then((a) => {
      setArt(a);
      setPhotos([]);
      if (a.category === "travel") axios.get(`${API}/travel/photos`, { params: { slug: a.slug } }).then((r) => setPhotos(r.data));
      fetchArticles({ category: a.category, limit: 4 }).then((d) => setRelated(d.items.filter((x) => x.id !== a.id).slice(0, 3)));
    }).catch(() => setMissing(true));
  }, [slug]);

  if (missing) return <main className="wrap section center" data-testid="article-not-found"><h1 className="serif-title">Post not found</h1><Link to="/" className="read-more">← Back home</Link></main>;
  if (!art) return <main className="wrap section center muted">Loading…</main>;
  const cat = catBySlug(art.category);

  return (
    <main data-testid="article-detail-container">
      <ReadingProgress target={bodyRef} />
      <article className="wrap narrow section fade-up">
        <div ref={bodyRef}><ArticleBody art={art} /></div>
        {art.category === "travel" && <ItineraryMap places={art.places} />}
        {photos.length > 0 && <TravelGallery photos={photos} title="✦ Photo Gallery ✦" />}
        <ShareButtons title={art.title} />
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
