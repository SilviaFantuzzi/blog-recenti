import { Link } from "react-router-dom";
import { Instagram } from "lucide-react";
import { CATEGORIES, INSTAGRAM_URL } from "@/constants/site";

export default function Footer() {
  return (
    <footer className="site-footer" data-testid="site-footer">
      <div className="wrap footer-inner">
        <div>
          <p className="brand light">Moonlit Archive ☾</p>
          <p className="footer-note">A quiet place for curious minds ♡</p>
          <a href={INSTAGRAM_URL} target="_blank" rel="noreferrer" className="footer-insta" data-testid="footer-instagram-link"><Instagram size={16} /> @silanarcheth</a>
        </div>
        <div className="footer-links">
          {CATEGORIES.map((c) => (
            <Link key={c.slug} to={c.path} data-testid={`footer-${c.slug}-link`}>{c.name}</Link>
          ))}
          <Link to="/about" data-testid="footer-about-link">About</Link>
        </div>
      </div>
      <p className="wrap footer-copy">© {new Date().getFullYear()} Moonlit Archive · Stay curious</p>
    </footer>
  );
}
