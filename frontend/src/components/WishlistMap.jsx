import { useEffect, useState } from "react";
import { MapContainer, TileLayer, Marker, Popup, useMap } from "react-leaflet";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import axios from "axios";
import { API } from "@/lib/api";

const star = L.divIcon({ className: "moon-pin wish", html: "<span><i>✦</i></span>", iconSize: [34, 34], iconAnchor: [17, 34], popupAnchor: [0, -30] });

function Fit({ items }) {
  const map = useMap();
  useEffect(() => {
    const t = setTimeout(() => {
      map.invalidateSize();
      if (items.length > 1) map.fitBounds(items.map((w) => [w.lat, w.lng]), { padding: [50, 50], maxZoom: 6 });
    }, 300);
    return () => clearTimeout(t);
  }, [map, items]);
  return null;
}

export default function WishlistMap() {
  const [items, setItems] = useState([]);
  useEffect(() => { axios.get(`${API}/travel/wishlist`).then((r) => setItems(r.data)); }, []);
  if (!items.length) return null;
  return (
    <section className="travel-map" data-testid="wishlist-section">
      <h2 className="script-title center">✦ Dream Destinations ✦</h2>
      <p className="center muted bookshelf-sub">The places I can't wait to discover, one day ♡</p>
      <div className="map-frame" data-testid="wishlist-map">
        <MapContainer center={[items[0].lat, items[0].lng]} zoom={4} scrollWheelZoom={false} style={{ height: "100%", width: "100%" }}>
          <Fit items={items} />
          <TileLayer attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
          {items.map((w) => (
            <Marker key={w.id} position={[w.lat, w.lng]} icon={star}>
              <Popup><div className="map-popup"><b>{w.city}</b>{w.note && <span>{w.note}</span>}</div></Popup>
            </Marker>
          ))}
        </MapContainer>
      </div>
      <div className="wish-chips">
        {items.map((w) => <span key={w.id} className="wish-chip" data-testid={`wish-chip-${w.id}`}>✦ {w.city}</span>)}
      </div>
    </section>
  );
}
