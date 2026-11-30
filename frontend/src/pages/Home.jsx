import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { CATEGORIES, IMAGES } from "@/constants/site";
import { fetchArticles } from "@/lib/api";
import ArticleCard from "@/components/ArticleCard";
import SubscribeBox from "@/components/SubscribeBox";
import AboutContent from "@/components/AboutContent";

const PAGE = 6;

function Latest() {
  const [data, setData] = useState({ items: [], total: 0 });
  const [page, setPage] = useState(0);
  useEffect(() => { fetchArticles({ limit: PAGE, skip: page * PAGE }).then(setData); }, [page]);
  const pages = Math.ceil(data.total / PAGE);
  return (
    <section className="wrap section" data-testid="recent-articles-container">
      <h2 className="script-title center">✦ Latest from the Archive ✦</h2>
      {data.items.length === 0 ? (
        <p className="center muted" data-testid="no-posts-msg">No posts were found.</p>
      ) : (
        <div className="post-grid">
          {data.items.map((a, i) => <ArticleCard key={a.id} article={a} index={i} />)}
        </div>
      )}
      {pages > 1 && (
        <div className="pager">
          <button disabled={page === 0} onClick={() => setPage(page - 1)} data-testid="pager-newer-btn">← Newer posts</button>
          <button disabled={page >= pages - 1} onClick={() => setPage(page + 1)} data-testid="pager-older-btn">Older posts →</button>
        </div>
      )}
    </section>
  );
}

export default function Home() {
  return (
    <main data-testid="home-page">
      <section className="hero" style={{ backgroundImage: `url(${IMAGES.hero})` }} data-testid="home-hero">
        <div className="hero-veil" />
        <div className="wrap hero-content fade-up">
          <p className="eyebrow light">Homepage ☾</p>
          <h1 className="hero-title">A quiet place for curious minds ♡</h1>
          <a href="#welcome" className="pill-btn light" data-testid="hero-discover-btn">Discover more</a>
        </div>
      </section>

      <section className="wrap tiles" data-testid="category-tiles">
        {CATEGORIES.map((c, i) => (
          <Link key={c.slug} to={c.path} className="tile fade-up" style={{ animationDelay: `${i * 80}ms` }} data-testid={`tile-${c.slug}`}>
            <img src={c.image} alt={c.name} />
          </Link>
        ))}
      </section>

      <section id="welcome" className="wrap section welcome" data-testid="welcome-section">
        <div className="welcome-head">
          <div>
            <h2 className="serif-title">Welcome to Moonlit Archive ☾</h2>
            <p className="lead">An open window into the things that make us feel, wonder, and see the world differently.</p>
          </div>
          <img src={IMAGES.sleeping} alt="Girl sleeping with her cat" className="sleeping-img" />
        </div>
        <div className="welcome-text">
          <p>Welcome to Moonlit Archive, a little corner of the internet dedicated to curiosity, creativity, and the beauty of discovering something new.</p>
          <p>Here, stories live beyond the pages of books, emotions linger long after the final scene of a film, and even the smallest details of everyday life can become something worth remembering.</p>
          <p>Through literature, cinema, psychology, photography, and travel, I collect thoughts, impressions, inspirations, and fragments of the world around me.</p>
          <p>Whether you're here to discover your next favourite book, explore the meaning behind a story, wander through beautiful places, or simply find a moment of inspiration, I hope you'll feel at home.</p>
          <p>Take your time, look around, and let curiosity lead the way.</p>
          <p><strong>There's always another story waiting to be discovered. ♡</strong></p>
        </div>
      </section>

      <Latest />

      <section className="wrap section narrow">
        <AboutContent />
      </section>
      <div className="wrap narrow"><SubscribeBox /></div>
    </main>
  );
}
