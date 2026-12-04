import { useEffect, useState } from "react";
import axios from "axios";
import { useAuth } from "@clerk/react";
import { toast } from "sonner";
import { Plus, Trash2 } from "lucide-react";
import { API, authed } from "@/lib/api";

export default function WishlistPanel() {
  const { getToken } = useAuth();
  const [items, setItems] = useState([]);
  const [city, setCity] = useState("");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const load = async () => setItems((await axios.get(`${API}/travel/wishlist`)).data);
  useEffect(() => { load(); }, []);

  const add = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      await axios.post(`${API}/travel/wishlist`, { city, note }, await authed(getToken));
      toast.success(`${city} added to your dream map ✦`);
      setCity(""); setNote("");
      load();
    } catch (err) {
      toast.error(err.response?.data?.detail || "Could not add the city");
    } finally {
      setBusy(false);
    }
  };
  const remove = async (w) => {
    await axios.delete(`${API}/travel/wishlist/${w.id}`, await authed(getToken));
    toast.success(`${w.city} removed`);
    load();
  };

  return (
    <div className="notion-panel" data-testid="admin-wishlist-panel">
      <h3 className="about-sub">Dream destinations ✦</h3>
      <p className="muted">Cities you add here appear as stars on the “Dream Destinations” map in the Travel Journal page.</p>
      <form className="wish-form" onSubmit={add}>
        <input required value={city} onChange={(e) => setCity(e.target.value)} placeholder="City, Country (e.g. Kyoto, Japan)" data-testid="wishlist-city-input" />
        <input value={note} onChange={(e) => setNote(e.target.value)} placeholder="Why? (optional)" data-testid="wishlist-note-input" />
        <button className="pill-btn small" disabled={busy} data-testid="wishlist-add-btn"><Plus size={14} /> {busy ? "Finding it…" : "Add"}</button>
      </form>
      <div className="admin-table" style={{ width: "100%" }}>
        {items.length === 0 && <p className="muted" style={{ padding: "14px 0" }}>No dream destinations yet.</p>}
        {items.map((w) => (
          <div className="admin-row" key={w.id} data-testid={`wishlist-row-${w.id}`}>
            <span className="admin-row-main"><b>✦ {w.city}</b> {w.note && <span className="meta">· {w.note}</span>}</span>
            <button className="icon-btn danger" onClick={() => remove(w)} data-testid={`wishlist-delete-btn-${w.id}`}><Trash2 size={15} /></button>
          </div>
        ))}
      </div>
    </div>
  );
}
