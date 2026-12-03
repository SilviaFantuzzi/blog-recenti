import { useEffect, useState } from "react";

export default function ReadingProgress({ target }) {
  const [pct, setPct] = useState(0);
  useEffect(() => {
    const onScroll = () => {
      const el = target.current;
      if (!el) return;
      const start = el.offsetTop - 80;
      const total = el.offsetHeight - window.innerHeight + 160;
      setPct(Math.min(100, Math.max(0, ((window.scrollY - start) / Math.max(total, 1)) * 100)));
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    return () => { window.removeEventListener("scroll", onScroll); window.removeEventListener("resize", onScroll); };
  }, [target]);
  return <div className="reading-progress" style={{ transform: `scaleX(${pct / 100})` }} data-testid="reading-progress-bar" data-progress={Math.round(pct)} />;
}
