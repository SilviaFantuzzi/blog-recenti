import { useEffect } from "react";
import { MapContainer, TileLayer, Marker, Popup, useMap } from "react-leaflet";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

const numPin = (n) => L.divIcon({ className: "moon-pin", html: `<span><i>${n}</i></span>`, iconSize: [34, 34], iconAnchor: [17, 34], popupAnchor: [0, -30] });

function FitBounds({ places }) {
  const map = useMap();
  useEffect(() => {
    const t = setTimeout(() => {
      map.invalidateSize();
      if (places.length > 1) map.fitBounds(places.map((p) => [p.lat, p.lng]), { padding: [40, 40], maxZoom: 15 });
    }, 300);
    return () => clearTimeout(t);
  }, [map, places]);
  return null;
}

export default function ItineraryMap({ places }) {
  if (!places?.length) return null;
  const mapsLink = (p) => `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(`${p.name}, ${p.address}`)}`;
  return (
    <section className="itinerary" data-testid="itinerary-section">
      <h2 className="script-title center">✦ My Itinerary ✦</h2>
      <div className="map-frame small" data-testid="itinerary-map">
        <MapContainer center={[places[0].lat, places[0].lng]} zoom={14} scrollWheelZoom={false} style={{ height: "100%", width: "100%" }}>
          <FitBounds places={places} />
          <TileLayer attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
          {places.map((p, i) => (
            <Marker key={`${p.name}-${i}`} position={[p.lat, p.lng]} icon={numPin(i + 1)}>
              <Popup><div className="map-popup">{p.photo && <img src={p.photo} alt={p.name} />}<b>{p.name}</b><span>{p.address}</span></div></Popup>
            </Marker>
          ))}
        </MapContainer>
      </div>
      <ol className="itinerary-list">
        {places.map((p, i) => (
          <li key={`${p.name}-${i}`} data-testid={`itinerary-place-${i}`}>
            <span className="it-num">{i + 1}</span>
            {p.photo ? <img src={p.photo} alt={p.name} className="it-photo" data-testid={`itinerary-photo-${i}`} /> : <span className="it-photo empty">☾</span>}
            <div>
              <b>{p.name}</b>
              <p className="meta">{p.address}</p>
            </div>
            <a href={mapsLink(p)} target="_blank" rel="noreferrer" className="icon-btn" data-testid={`itinerary-directions-${i}`}>Directions ↗</a>
          </li>
        ))}
      </ol>
    </section>
  );
}
