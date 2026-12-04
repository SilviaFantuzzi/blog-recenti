import { useEffect, useState } from "react";
import { Search } from "lucide-react";
import { fetchArticles } from "@/lib/api";
import { catBySlug } from "@/constants/site";
import ArticleCard from "@/components/ArticleCard";
import BookShelf from "@/components/BookShelf";
import TravelMap from "@/components/TravelMap";
import WishlistMap from "@/components/WishlistMap";
import TravelGallery from "@/components/TravelGallery";
import axios from "axios";
import { API } from "@/lib/api";

export default function CategoryPage({ slug }) {
  const cat = catBySlug(slug);
  const [q, setQ] = useState("");
  const [data, setData] = useState(null);
  const [photos, setPhotos] = useState([]);
  useEffect(() => { if (slug === "travel") axios.get(`${API}/travel/photos`).then((r) => setPhotos(r.data)); }, [slug]);
  useEffect(() => {
    const t = setTimeout(() => fetchArticles({ category: slug, q: q || undefined, limit: 60 }).then(setData), 250);
    return () => clearTimeout(t);
  }, [slug, q]);

  return (
    <main className="wrap section" data-testid="category-page-container">
      <header className="cat-head fade-up">
        <img src={cat.image} alt={cat.name} className="cat-head-img" />
        <div>
          <p className="eyebrow">Category · {data ? `${data.total} ${data.total === 1 ? "post" : "posts"}` : "…"}</p>
          <h1 className="serif-title big" data-testid="category-title">{cat.name}</h1>
          <p className="lead">{cat.intro}</p>
          <label className="search-box">
            <Search size={16} />
            <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search in this category…" data-testid="category-filter-input" />
          </label>
        </div>
      </header>
      {slug === "books" && data && !q && <BookShelf books={data.items} />}
      {slug === "travel" && !q && <TravelMap />}
      {data && data.items.length === 0 && <p className="center muted" data-testid="no-posts-msg">No posts were found.</p>}
      <div className="post-grid">
        {data?.items.map((a, i) => <ArticleCard key={a.id} article={a} index={i} />)}
      </div>
      {slug === "travel" && !q && <TravelGallery photos={photos} showSource />}
      {slug === "travel" && !q && <div style={{ marginTop: 72 }}><WishlistMap /></div>}
    </main>
  );
}
