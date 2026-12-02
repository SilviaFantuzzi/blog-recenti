import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { Search } from "lucide-react";
import { fetchArticles } from "@/lib/api";
import ArticleCard from "@/components/ArticleCard";

export default function SearchPage() {
  const [params] = useSearchParams();
  const q = params.get("q") || "";
  const [input, setInput] = useState(q);
  const [data, setData] = useState(null);
  const navigate = useNavigate();

  useEffect(() => {
    setInput(q);
    if (!q) return setData({ items: [], total: 0 });
    setData(null);
    fetchArticles({ q, limit: 60 }).then(setData);
  }, [q]);

  return (
    <main className="wrap section" data-testid="search-page">
      <p className="eyebrow">Search the archive</p>
      <h1 className="serif-title big">{q ? <>Results for “{q}”</> : "What are you looking for?"}</h1>
      <form className="search-box" onSubmit={(e) => { e.preventDefault(); navigate(`/search?q=${encodeURIComponent(input.trim())}`); }}>
        <Search size={16} />
        <input value={input} onChange={(e) => setInput(e.target.value)} placeholder="Books, films, ideas…" data-testid="search-page-input" />
      </form>
      <p className="meta" style={{ margin: "20px 0 48px" }} data-testid="search-results-count">
        {data ? `${data.total} ${data.total === 1 ? "post" : "posts"} found` : "Searching…"}
      </p>
      {data && q && data.items.length === 0 && <p className="muted" data-testid="no-posts-msg">No posts were found. Try another word ♡</p>}
      <div className="post-grid">{data?.items.map((a, i) => <ArticleCard key={a.id} article={a} index={i} />)}</div>
    </main>
  );
}
