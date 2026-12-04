import { useCallback, useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { Link } from "react-router-dom";
import { ChevronLeft, ChevronRight, X } from "lucide-react";

export default function TravelGallery({ photos, title = "✦ Travel Gallery ✦", showSource = false }) {
  const [open, setOpen] = useState(-1);
  const close = () => setOpen(-1);
  const move = useCallback((d) => setOpen((i) => (i + d + photos.length) % photos.length), [photos.length]);

  useEffect(() => {
    if (open < 0) return undefined;
    const onKey = (e) => {
      if (e.key === "Escape") close();
      if (e.key === "ArrowRight") move(1);
      if (e.key === "ArrowLeft") move(-1);
    };
    document.body.style.overflow = "hidden";
    window.addEventListener("keydown", onKey);
    return () => { window.removeEventListener("keydown", onKey); document.body.style.overflow = ""; };
  }, [open, move]);

  if (!photos.length) return null;
  const cur = photos[open];
  return (
    <section className="gallery" data-testid="travel-gallery">
      <h2 className="script-title center">{title}</h2>
      <div className="gallery-grid">
        {photos.map((p, i) => (
          <button key={`${p.src}-${i}`} className="gallery-item fade-up" style={{ animationDelay: `${(i % 8) * 60}ms` }} onClick={() => setOpen(i)} data-testid={`gallery-item-${i}`}>
            <img src={p.src} alt={p.alt} loading="lazy" />
          </button>
        ))}
      </div>
      {cur && createPortal(
        <div className="lightbox" onClick={close} data-testid="gallery-lightbox">
          <button className="lb-btn lb-close" onClick={close} aria-label="Close" data-testid="lightbox-close-btn"><X size={22} /></button>
          {photos.length > 1 && <button className="lb-btn lb-prev" onClick={(e) => { e.stopPropagation(); move(-1); }} aria-label="Previous" data-testid="lightbox-prev-btn"><ChevronLeft size={28} /></button>}
          <figure className="lb-figure" onClick={(e) => e.stopPropagation()}>
            <img src={cur.src} alt={cur.alt} data-testid="lightbox-image" />
            <figcaption>
              {cur.alt && <span>{cur.alt}</span>}
              {showSource && <Link to={`/post/${cur.slug}`} onClick={close} className="lb-source" dangerouslySetInnerHTML={{ __html: `From: ${cur.title}` }} />}
              <span className="lb-count" data-testid="lightbox-counter">{open + 1} / {photos.length}</span>
            </figcaption>
          </figure>
          {photos.length > 1 && <button className="lb-btn lb-next" onClick={(e) => { e.stopPropagation(); move(1); }} aria-label="Next" data-testid="lightbox-next-btn"><ChevronRight size={28} /></button>}
        </div>,
        document.body
      )}
    </section>
  );
}
