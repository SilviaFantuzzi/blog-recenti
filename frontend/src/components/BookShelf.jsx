import { Link } from "react-router-dom";

const strip = (s) => (s || "").replace(/<[^>]+>/g, "").replace(/&[a-z#0-9]+;/gi, " ");

export default function BookShelf({ books }) {
  const withCovers = books.filter((b) => b.cover_image);
  if (!withCovers.length) return null;
  return (
    <section className="bookshelf" data-testid="bookshelf-section">
      <h2 className="script-title center">✦ My Bookshelf ✦</h2>
      <p className="center muted bookshelf-sub">Every book I've reviewed so far — pick one from the shelf ♡</p>
      <div className="shelf">
        {withCovers.map((b, i) => (
          <Link key={b.id} to={`/post/${b.slug}`} className="shelf-book fade-up" style={{ animationDelay: `${i * 70}ms` }} data-testid={`shelf-book-${b.slug}`}>
            <img src={b.cover_image} alt={strip(b.title)} loading="lazy" />
            <span className="shelf-title">{strip(b.title).split(":")[0]}</span>
          </Link>
        ))}
      </div>
    </section>
  );
}
