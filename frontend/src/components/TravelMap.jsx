import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { MapContainer, TileLayer, Marker, Popup, useMap } from "react-leaflet";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import axios from "axios";
import { API } from "@/lib/api";

const pin = L.divIcon({ className: "moon-pin", html: "<span><i>☾</i></span>", iconSize: [34, 34], iconAnchor: [17, 34], popupAnchor: [0, -30] });
function FixSize() {
  const map = useMap();
  useEffect(() => { const t = setTimeout(() => map.invalidateSize(), 300); return () => clearTimeout(t); }, [map]);
  return null;
}

const strip = (s) => (s || "").replace(/<[^>]+>/g, "");

export default function TravelMap() {
  const [places, setPlaces] = useState(null);
  useEffect(() => { axios.get(`${API}/travel/places`).then((r) => setPlaces(r.data)); }, []);
  if (!places || !places.length) return null;
  const center = [places.reduce((s, p) => s + p.lat, 0) / places.length, places.reduce((s, p) => s + p.lng, 0) / places.length];

  return (
    <section className="travel-map" data-testid="travel-map-section">
      <h2 className="script-title center">✦ Places I've Written About ✦</h2>
      <div className="map-frame" data-testid="travel-map">
        <MapContainer center={center} zoom={places.length > 1 ? 4 : 5} scrollWheelZoom={false} style={{ height: "100%", width: "100%" }}>
          <FixSize />
          <TileLayer attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
          {places.map((p) => (
            <Marker key={p.slug} position={[p.lat, p.lng]} icon={pin}>
              <Popup>
                <div className="map-popup" data-testid={`map-popup-${p.slug}`}>
                  {p.cover_image && <img src={p.cover_image} alt="" />}
                  <b>{p.location}</b>
                  <Link to={`/post/${p.slug}`}>{strip(p.title)} →</Link>
                </div>
              </Popup>
            </Marker>
          ))}
        </MapContainer>
      </div>
    </section>
  );
}
