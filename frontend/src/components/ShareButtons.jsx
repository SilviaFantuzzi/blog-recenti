import { Facebook, Instagram, MessageCircle, Link2 } from "lucide-react";
import { toast } from "sonner";

export default function ShareButtons({ title }) {
  const url = window.location.href;
  const text = `${title.replace(/<[^>]+>|&[a-z#0-9]+;/gi, " ").trim()} — Moonlit Archive ☾`;
  const open = (href) => window.open(href, "_blank", "noopener,noreferrer,width=640,height=560");

  const copy = async (msg) => {
    try {
      await navigator.clipboard.writeText(url);
      toast.success(msg);
    } catch {
      toast.error("Could not copy the link");
    }
  };

  const instagram = async () => {
    if (navigator.share) {
      try { await navigator.share({ title: text, url }); } catch {}
      return;
    }
    copy("Link copied — paste it in your Instagram story or bio ♡");
  };

  return (
    <div className="share" data-testid="share-buttons">
      <span className="share-label">Share this story</span>
      <div className="share-row">
        <button className="share-btn" onClick={instagram} data-testid="share-instagram-btn"><Instagram size={16} /> Instagram</button>
        <button className="share-btn" onClick={() => open(`https://www.facebook.com/sharer/sharer.php?u=${encodeURIComponent(url)}`)} data-testid="share-facebook-btn"><Facebook size={16} /> Facebook</button>
        <button className="share-btn" onClick={() => open(`https://wa.me/?text=${encodeURIComponent(`${text} ${url}`)}`)} data-testid="share-whatsapp-btn"><MessageCircle size={16} /> WhatsApp</button>
        <button className="share-btn" onClick={() => copy("Link copied ♡")} data-testid="share-copy-btn"><Link2 size={16} /> Copy link</button>
      </div>
    </div>
  );
}
