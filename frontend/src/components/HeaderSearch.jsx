import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Search, X } from "lucide-react";

export default function HeaderSearch() {
  const [open, setOpen] = useState(false);
  const [q, setQ] = useState("");
  const navigate = useNavigate();
  const submit = (e) => {
    e.preventDefault();
    if (!q.trim()) return;
    navigate(`/search?q=${encodeURIComponent(q.trim())}`);
    setOpen(false);
    setQ("");
  };
  if (!open) return (
    <button className="theme-toggle" onClick={() => setOpen(true)} aria-label="Search" data-testid="header-search-btn"><Search size={17} /></button>
  );
  return (
    <form className="header-search" onSubmit={submit} data-testid="header-search-form">
      <Search size={15} />
      <input autoFocus value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search the archive…" data-testid="header-search-input" />
      <button type="button" onClick={() => setOpen(false)} aria-label="Close search" data-testid="header-search-close"><X size={15} /></button>
    </form>
  );
}
