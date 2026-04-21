"""
Keşif atışı v2: Düzce Üniversitesi Konuralp Kampüsü için OSM veri kapsamı.

v1'den farkı: BBOX artık HARDCODED değil. Script önce kampüsün OSM'deki
resmi kaydını bulur (way/190316275 veya Nominatim araması), geometrisinden
tam bounding box türetir, sonra keşfi bu BBOX ile yapar.

Ek olarak kampüs sınırı interaktif haritada ayrı bir katman olarak gösterilir,
böylece "kampüs içi / dışı" ayrımı gözle kolayca doğrulanır.

Çalıştırma:
    conda activate cbs
    python scripts/kesif.py
"""
import json
import statistics
import time
from pathlib import Path

import requests

# Mapcarta üzerinden doğrulanan OSM Way ID
# Kaynak: https://mapcarta.com/W190316275 (Düzce Üni. Konuralp Yerleşkesi)
CAMPUS_OSM_WAY_ID = 190316275

# Yedek: Nominatim'den arama ile bulma sorgusu
CAMPUS_SEARCH_QUERY = "Düzce Üniversitesi Konuralp Yerleşkesi"

OVERPASS_ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.openstreetmap.ru/api/interpreter",
]

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"

HEADERS = {
    "User-Agent": "cbs-project-duzce/1.0 (educational project)",
    "Accept": "application/json",
}


# ---------------------------------------------------------------------------
# HTTP katmanı
# ---------------------------------------------------------------------------
def overpass_query(query: str, max_retries: int = 3, timeout: int = 60) -> dict:
    last_error = None
    for attempt in range(max_retries):
        for endpoint in OVERPASS_ENDPOINTS:
            try:
                resp = requests.post(
                    endpoint,
                    data={"data": query},
                    headers=HEADERS,
                    timeout=timeout,
                )
                if resp.status_code == 200:
                    return resp.json()
                if resp.status_code in (429, 504):
                    last_error = f"{endpoint} -> HTTP {resp.status_code}"
                    print(f"   ⚠️  {last_error}, 5 sn bekleyip başka mirror...")
                    time.sleep(5)
                    continue
                raise RuntimeError(
                    f"Overpass {endpoint} -> HTTP {resp.status_code}\n"
                    f"Body: {resp.text[:500]}"
                )
            except requests.RequestException as e:
                last_error = f"{endpoint} -> {e}"
                print(f"   ⚠️  {last_error}")
                continue
        wait = 10 * (attempt + 1)
        print(f"   ⚠️  Tüm mirror'lar başarısız, {wait} sn bekleyip tekrar...")
        time.sleep(wait)
    raise RuntimeError(f"Overpass tüm denemeler başarısız. Son hata: {last_error}")


def nominatim_search(q: str) -> list:
    # Nominatim 1 istek/sn limit politikasına saygı
    time.sleep(1)
    resp = requests.get(
        NOMINATIM_URL,
        params={
            "q": q,
            "format": "json",
            "limit": 5,
            "polygon_geojson": 1,
            "addressdetails": 1,
        },
        headers=HEADERS,
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()


# ---------------------------------------------------------------------------
# Stage 0: Kampüsü bul, BBOX türet
# ---------------------------------------------------------------------------
print("=" * 72)
print("🔬 KEŞIF v2: DÜZCE ÜNI. KONURALP KAMPÜS")
print("=" * 72)

print("\n📌 Stage 0 — Kampüs konumu tespit ediliyor...")

# Yaklaşım A: Bilinen OSM Way ID ile doğrudan çek
print(f"\n   A) OSM way({CAMPUS_OSM_WAY_ID}) çekiliyor...")
q_campus = f"""
[out:json][timeout:25];
way({CAMPUS_OSM_WAY_ID});
out geom tags;
"""
campus_geom = None
campus_tags = {}
try:
    data = overpass_query(q_campus)
    ways = [e for e in data.get("elements", []) if e["type"] == "way"]
    if ways:
        w = ways[0]
        campus_geom = w.get("geometry", [])
        campus_tags = w.get("tags", {})
        print(f"      ✅ Bulundu: {campus_tags.get('name', '(isimsiz)')}")
        print(f"         tags: amenity={campus_tags.get('amenity')} "
              f"landuse={campus_tags.get('landuse')}")
        print(f"         {len(campus_geom)} koordinat noktası")
    else:
        print("      ⚠️  Way bulunamadı")
except Exception as e:
    print(f"      ⚠️  Hata: {e}")

# Yaklaşım B: Nominatim arama (yedek / doğrulama)
print(f"\n   B) Nominatim'de '{CAMPUS_SEARCH_QUERY}' aranıyor...")
nominatim_results = []
try:
    nominatim_results = nominatim_search(CAMPUS_SEARCH_QUERY)
    print(f"      {len(nominatim_results)} sonuç:")
    for i, r in enumerate(nominatim_results[:5]):
        bb = r.get("boundingbox", [])
        print(f"        {i+1}. {r.get('display_name', '')[:80]}")
        print(f"           osm_type={r.get('osm_type')} "
              f"osm_id={r.get('osm_id')} "
              f"class={r.get('class')} type={r.get('type')}")
        print(f"           lat={r.get('lat')} lon={r.get('lon')} "
              f"bbox={bb}")
except Exception as e:
    print(f"      ⚠️  Hata: {e}")

# BBOX türet — öncelik OSM way geometrisi, yoksa Nominatim
if campus_geom:
    lats = [p["lat"] for p in campus_geom]
    lons = [p["lon"] for p in campus_geom]
    lat_min, lat_max = min(lats), max(lats)
    lon_min, lon_max = min(lons), max(lons)
    bbox_source = f"OSM way({CAMPUS_OSM_WAY_ID}) geometrisi"
elif nominatim_results:
    bb = nominatim_results[0]["boundingbox"]  # [lat_min, lat_max, lon_min, lon_max]
    lat_min, lat_max = float(bb[0]), float(bb[1])
    lon_min, lon_max = float(bb[2]), float(bb[3])
    bbox_source = "Nominatim ilk sonucu"
else:
    raise RuntimeError(
        "Hem OSM Way hem Nominatim boş döndü — kampüsü bulamadık. "
        "Yusuf'a bildir."
    )

# Küçük margin (çevre yolları ve durakları da görmek için ~50m)
MARGIN = 0.0005  # ~50 metre
lat_min -= MARGIN
lat_max += MARGIN
lon_min -= MARGIN
lon_max += MARGIN

BBOX = f"{lat_min},{lon_min},{lat_max},{lon_max}"

print(f"\n✅ Stage 0 tamam. Kaynak: {bbox_source}")
print(f"   BBOX (lat_min,lon_min,lat_max,lon_max + {MARGIN}° margin):")
print(f"   {BBOX}")
approx_w_km = (lon_max - lon_min) * 111 * 0.76  # Düzce enleminde ~76% cos
approx_h_km = (lat_max - lat_min) * 111
print(f"   Yaklaşık boyut: {approx_w_km:.2f} km × {approx_h_km:.2f} km")

# ---------------------------------------------------------------------------
# Stage 1: Keşif (bina / POI / yol sayıları)
# ---------------------------------------------------------------------------
print("\n" + "=" * 72)
print("📊 Stage 1 — Veri kapsamı sayımı (doğru BBOX ile)")
print("=" * 72)

print("\n🏢 Binalar...")
q_bld = f"""
[out:json][timeout:30];
(way["building"]({BBOX}););
out tags;
"""
data = overpass_query(q_bld)
buildings = [e for e in data.get("elements", []) if e["type"] == "way"]
named = [w for w in buildings if w.get("tags", {}).get("name")]
print(f"   Toplam bina: {len(buildings)}")
print(f"   İsimli bina: {len(named)}")

if named:
    print("\n   📋 Tüm isimli binalar:")
    for w in named:
        t = w.get("tags", {})
        print(f"      • {t.get('name'):<50s}  [tip: {t.get('building', 'yes')}]")

print("\n📌 POI...")
q_poi = f"""
[out:json][timeout:30];
(
  node["amenity"]({BBOX});
  node["shop"]({BBOX});
  node["public_transport"]({BBOX});
  node["highway"="bus_stop"]({BBOX});
  node["leisure"]({BBOX});
);
out tags;
"""
data = overpass_query(q_poi)
pois = [e for e in data.get("elements", []) if e["type"] == "node"]
print(f"   Toplam POI: {len(pois)}")

cats = {}
for n in pois:
    t = n.get("tags", {})
    c = (t.get("amenity") or t.get("shop") or t.get("highway")
         or t.get("public_transport") or t.get("leisure") or "diğer")
    cats.setdefault(c, []).append(n)
print("   📋 Kategorilere göre:")
for c, ns in sorted(cats.items(), key=lambda x: -len(x[1])):
    print(f"      • {c}: {len(ns)}")
    for n in ns[:3]:
        name = n.get("tags", {}).get("name", "İsimsiz")
        print(f"         - {name}")

print("\n🛣️  Yollar...")
q_road = f"""
[out:json][timeout:30];
(way["highway"]({BBOX}););
out tags;
"""
data = overpass_query(q_road)
roads = [e for e in data.get("elements", []) if e["type"] == "way"]
print(f"   Toplam yol segmenti: {len(roads)}")
rt = {}
for w in roads:
    t = w.get("tags", {}).get("highway", "?")
    rt[t] = rt.get(t, 0) + 1
print("   📋 Yol tiplerine göre:")
for t, c in sorted(rt.items(), key=lambda x: -x[1]):
    print(f"      • {t}: {c}")

# ---------------------------------------------------------------------------
# Stage 2: İnteraktif HTML
# ---------------------------------------------------------------------------
print("\n" + "=" * 72)
print("🗺️  Stage 2 — İnteraktif harita üretiliyor")
print("=" * 72)

q_all = f"""
[out:json][timeout:60];
(
  way["building"]({BBOX});
  node["amenity"]({BBOX});
  node["shop"]({BBOX});
  node["highway"="bus_stop"]({BBOX});
  node["leisure"]({BBOX});
  way["highway"]({BBOX});
);
out geom;
"""
data = overpass_query(q_all)
elements = data.get("elements", [])
print(f"   {len(elements)} element geometri ile çekildi.")

features = []

# Kampüs sınırı katmanı (belirgin)
if campus_geom:
    coords = [[p["lon"], p["lat"]] for p in campus_geom]
    if len(coords) > 2 and coords[0] != coords[-1]:
        coords.append(coords[0])
    features.append({
        "type": "Feature",
        "geometry": {"type": "Polygon", "coordinates": [coords]},
        "properties": {
            "kind": "campus_boundary",
            "name": campus_tags.get("name", "Konuralp Yerleşkesi"),
        },
    })

for e in elements:
    tags = e.get("tags", {})

    if e["type"] == "way" and tags.get("building"):
        geom = e.get("geometry", [])
        coords = [[p["lon"], p["lat"]] for p in geom]
        if len(coords) > 2 and coords[0] != coords[-1]:
            coords.append(coords[0])
        if len(coords) >= 4:
            features.append({
                "type": "Feature",
                "geometry": {"type": "Polygon", "coordinates": [coords]},
                "properties": {
                    "kind": "building",
                    "name": tags.get("name", ""),
                    "building": tags.get("building", "yes"),
                },
            })

    elif e["type"] == "way" and tags.get("highway"):
        geom = e.get("geometry", [])
        coords = [[p["lon"], p["lat"]] for p in geom]
        if len(coords) >= 2:
            features.append({
                "type": "Feature",
                "geometry": {"type": "LineString", "coordinates": coords},
                "properties": {
                    "kind": "highway",
                    "name": tags.get("name", ""),
                    "highway": tags.get("highway", ""),
                },
            })

    elif e["type"] == "node":
        features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [e["lon"], e["lat"]]},
            "properties": {
                "kind": "poi",
                "name": tags.get("name", ""),
                "amenity": tags.get("amenity", ""),
                "shop": tags.get("shop", ""),
                "highway": tags.get("highway", ""),
                "leisure": tags.get("leisure", ""),
            },
        })

center_lat = (lat_min + lat_max) / 2
center_lon = (lon_min + lon_max) / 2
geojson = {"type": "FeatureCollection", "features": features}

html = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>Konuralp Keşif Haritası v2</title>
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
  <style>
    html, body, #m {{ height: 100%; margin: 0; }}
    .legend {{
      background: white; padding: 10px 14px; border-radius: 6px;
      box-shadow: 0 1px 4px rgba(0,0,0,0.3); font-family: sans-serif;
      font-size: 13px; line-height: 1.7;
    }}
    .legend .sw {{
      display: inline-block; width: 14px; height: 14px;
      margin-right: 8px; vertical-align: middle; border-radius: 2px;
    }}
    .info {{ background: white; padding: 6px 10px; border-radius: 4px;
      box-shadow: 0 1px 3px rgba(0,0,0,0.3); font-family: sans-serif;
      font-size: 12px; max-width: 300px; }}
  </style>
</head>
<body>
<div id="m"></div>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
const map = L.map('m').setView([{center_lat}, {center_lon}], 17);

L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
  attribution: '© OpenStreetMap',
  maxZoom: 19
}}).addTo(map);

const data = {json.dumps(geojson)};

L.geoJSON(data, {{
  style: f => {{
    const k = f.properties.kind;
    if (k === 'campus_boundary') {{
      return {{ color: '#ff6f00', weight: 3, fillColor: '#ff6f00',
               fillOpacity: 0.08, dashArray: '6 4' }};
    }}
    if (k === 'building') {{
      return {{ color: '#d32f2f', weight: 1, fillOpacity: 0.35 }};
    }}
    return {{ color: '#1976d2', weight: 2 }};
  }},
  pointToLayer: (f, ll) => L.circleMarker(ll, {{
    radius: 5, color: '#2e7d32', fillColor: '#66bb6a',
    fillOpacity: 0.85, weight: 1
  }}),
  onEachFeature: (f, layer) => {{
    const p = f.properties;
    const detail = Object.entries(p)
      .filter(([k, v]) => v)
      .map(([k, v]) => `<b>${{k}}:</b> ${{v}}`)
      .join('<br>');
    layer.bindPopup(`<div style="max-width:280px">${{detail}}</div>`);
  }}
}}).addTo(map);

const legend = L.control({{ position: 'bottomright' }});
legend.onAdd = () => {{
  const div = L.DomUtil.create('div', 'legend');
  div.innerHTML = `
    <b>Konuralp Keşif Haritası</b><br>
    <span class="sw" style="background:#ff6f00;opacity:0.4"></span>Kampüs sınırı<br>
    <span class="sw" style="background:#d32f2f"></span>Binalar ({len(buildings)})<br>
    <span class="sw" style="background:#1976d2"></span>Yollar ({len(roads)})<br>
    <span class="sw" style="background:#66bb6a;border-radius:50%"></span>POI ({len(pois)})
  `;
  return div;
}};
legend.addTo(map);

const info = L.control({{ position: 'topright' }});
info.onAdd = () => {{
  const div = L.DomUtil.create('div', 'info');
  div.innerHTML = `<b>Kaynak:</b> {bbox_source}<br>` +
                  `<b>Alan:</b> yakl. {approx_w_km:.2f}×{approx_h_km:.2f} km`;
  return div;
}};
info.addTo(map);
</script>
</body>
</html>"""

out = Path("data/processed/kesif.html")
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(html, encoding="utf-8")
print(f"   ✅ Harita yazıldı: {out.resolve()}")

# Ayrıca BBOX'ı metin dosyası olarak da kaydet — sonraki scriptler için referans
Path("data/processed/bbox.txt").write_text(BBOX + "\n", encoding="utf-8")
print(f"   ✅ BBOX kaydedildi: data/processed/bbox.txt")

print("\n" + "=" * 72)
print("✅ KEŞIF TAMAMLANDI")
print(f"   Konum kaynağı: {bbox_source}")
print(f"   Özet: {len(buildings)} bina ({len(named)} isimli) | "
      f"{len(pois)} POI | {len(roads)} yol")
print(f"   Kampüs sınırı: {'✅ Dahil' if campus_geom else '❌ Bulunamadı'}")
print("=" * 72)