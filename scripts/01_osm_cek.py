"""
01_osm_cek.py — Üretim scripti.

Konuralp Kampüsü'nün OSM verisini çeker, temizler, kategorize eder ve
QGIS'in direkt açabileceği tek bir GeoPackage (.gpkg) dosyası üretir.

Çıktı:
    output/kampus.gpkg
        ├─ kampus_sinir   (Polygon)
        ├─ binalar        (Polygon, kategori sütunuyla)
        ├─ poi_noktalari  (Point, kategori sütunuyla)
        ├─ yollar         (LineString, uzunluk + tip)
        └─ yaya_ag        (LineString — network analizi için)

Çalıştırma:
    conda activate cbs
    python scripts/01_osm_cek.py
"""
from __future__ import annotations

import time
import unicodedata
from pathlib import Path

import geopandas as gpd
import pandas as pd
import requests
from shapely.geometry import LineString, Point, Polygon

# ---------------------------------------------------------------------------
# Sabitler
# ---------------------------------------------------------------------------
CAMPUS_OSM_WAY_ID = 190316275
MARGIN_DEG = 0.0005  # ~50 m

OVERPASS_ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.openstreetmap.ru/api/interpreter",
]

HEADERS = {
    "User-Agent": "cbs-project-duzce/1.0 (educational project)",
    "Accept": "application/json",
}

OUTPUT_DIR = Path("output")
GPKG_PATH = OUTPUT_DIR / "kampus.gpkg"

# ---------------------------------------------------------------------------
# Bina kategori eşleştirmesi — isim anahtar sözcüklerine göre
# ---------------------------------------------------------------------------
BUILDING_CATEGORY_RULES_RAW = [
    # (kategori, [insan-okur anahtar kelimeler — runtime'da fold_turkish'ten geçer])
    ("akademik", [
        "fakülte", "fakultesi", "dekanlık", "dekanlik", "dekan",
        "derslik", "anfi", "bölüm", "bolum", "yüksekokul", "yuksekokul",
        "enstitü", "enstitu", "myo", "okul",
    ]),
    ("saglik",   ["hastane", "poliklinik", "morfoloji", "acil", "klinik", "tıp", "tip"]),
    ("sosyal",   ["yemekhane", "kantin", "kafe", "kafeterya", "cafe", "restoran"]),
    ("kultur",   ["kütüphane", "kutuphane", "cami", "mescit", "tiyatro",
                  "kültür", "kultur", "konferans", "müze", "muze"]),
    ("spor",     ["spor", "stad", "havuz", "saha", "kort", "jimnastik", "fitness"]),
    ("idari",    ["rektörlük", "rektorluk", "rektörlüğü", "rektorlugu",
                  "müdürlük", "mudurluk", "idari", "başkanlık", "baskanlik",
                  "daire", "koordinatörlük", "koordinatorluk"]),
    ("konut",    ["yurt", "lojman", "kyk", "pansiyon", "konut"]),
    ("ulasim",   ["otopark", "giriş", "giris", "kavşak", "kavsak",
                  "durağı", "duragi", "durak", "minibüs", "minibus",
                  "otobüs", "otobus", "taksi", "servis aracı", "servis araci"]),
    ("cocuk",    ["kreş", "kres", "anaokulu"]),
    ("teknoloji",["teknopark", "teknokent", "dübit", "dubit", "tübitak",
                  "tubitak", "ar-ge", "araştırma", "arastirma", "ofis"]),
    ("ticaret",  ["banka", "atm", "market", "dükkan", "dukkan", "kooperatif"]),
]


def fold_turkish(s: str) -> str:
    """Türkçe karakterleri ASCII'ye katla ve küçük harfe çevir.
    'DÜBİT' -> 'dubit', 'Ormancılık' -> 'ormancilik'."""
    if not s:
        return ""
    s = s.replace("ı", "i").replace("I", "i")  # NFKD'nin atladığı dotless i
    s = unicodedata.normalize("NFKD", s)
    s = s.encode("ASCII", "ignore").decode("ASCII")
    return s.lower()


BUILDING_CATEGORY_RULES = [
    (cat, [fold_turkish(kw) for kw in kws])
    for cat, kws in BUILDING_CATEGORY_RULES_RAW
]


POI_CATEGORY_MAP = {
    # amenity
    "cafe":          ("sosyal",   "Kafe"),
    "restaurant":    ("sosyal",   "Restoran / Yemekhane"),
    "fast_food":     ("sosyal",   "Fast Food"),
    "bar":           ("sosyal",   "Bar"),
    "library":       ("kultur",   "Kütüphane"),
    "theatre":       ("kultur",   "Tiyatro"),
    "place_of_worship": ("kultur","İbadet Yeri"),
    "pharmacy":      ("saglik",   "Eczane"),
    "hospital":      ("saglik",   "Hastane"),
    "clinic":        ("saglik",   "Klinik"),
    "doctors":       ("saglik",   "Doktor"),
    "atm":           ("ticaret",  "ATM"),
    "bank":          ("ticaret",  "Banka"),
    "post_office":   ("idari",    "Postane"),
    "parking":       ("ulasim",   "Otopark"),
    "bus_station":   ("ulasim",   "Otobüs Terminali"),
    "fuel":          ("ulasim",   "Akaryakıt"),
    "university":    ("akademik", "Üniversite Noktası"),
    "school":        ("akademik", "Okul"),
    "kindergarten":  ("cocuk",    "Anaokulu"),
    "toilets":       ("servis",   "Tuvalet"),
    "drinking_water":("servis",   "İçme Suyu"),
    "bench":         ("sosyal",   "Bank"),
    "shelter":       ("ulasim",   "Barınak"),
    "vending_machine":("servis",  "Otomat"),
    "waste_basket":  ("servis",   "Çöp Kutusu"),
    # shop
    "convenience":   ("ticaret",  "Market"),
    "supermarket":   ("ticaret",  "Market"),
    "stationery":    ("ticaret",  "Kırtasiye"),
    "bakery":        ("ticaret",  "Fırın"),
    "books":         ("ticaret",  "Kitapçı"),
    "copyshop":      ("ticaret",  "Fotokopi"),
    "hairdresser":   ("ticaret",  "Kuaför"),
    # leisure
    "park":          ("kultur",   "Park"),
    "pitch":         ("spor",     "Spor Sahası"),
    "sports_centre": ("spor",     "Spor Merkezi"),
    "swimming_pool": ("spor",     "Yüzme Havuzu"),
    "fitness_centre":("spor",     "Fitness"),
    "playground":    ("cocuk",    "Çocuk Parkı"),
    "garden":        ("kultur",   "Bahçe"),
    # public_transport / highway
    "bus_stop":      ("ulasim",   "Otobüs Durağı"),
    "platform":      ("ulasim",   "Peron"),
}

YAYA_AG_TIPLERI = {"footway", "path", "pedestrian", "steps", "living_street"}


# ---------------------------------------------------------------------------
# HTTP helper
# ---------------------------------------------------------------------------
def overpass_query(query: str, max_retries: int = 3, timeout: int = 90) -> dict:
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


# ---------------------------------------------------------------------------
# Kategori sınıflandırma
# ---------------------------------------------------------------------------
def classify_building(tags: dict) -> str:
    """Bina adı + building tipine göre kategori belirler."""
    name = fold_turkish(tags.get("name") or "")
    btype = (tags.get("building") or "").lower()
    amenity = (tags.get("amenity") or "").lower()

    # Önce amenity etiketine bak (daha güçlü sinyal)
    if amenity in {"university", "school"}:
        return "akademik"
    if amenity in {"hospital", "clinic", "doctors"}:
        return "saglik"
    if amenity == "place_of_worship":
        return "kultur"
    if amenity in {"cafe", "restaurant", "fast_food", "bar"}:
        return "sosyal"
    if amenity in {"bank", "atm", "post_office"}:
        return "ticaret"
    if amenity == "parking":
        return "ulasim"

    # Sonra building tipine bak
    if btype in {"dormitory", "apartments", "residential", "house"}:
        return "konut"
    if btype in {"mosque", "church", "chapel", "temple"}:
        return "kultur"
    if btype in {"school", "university"}:
        return "akademik"
    if btype in {"hospital"}:
        return "saglik"
    if btype in {"sports_hall", "stadium"}:
        return "spor"
    if btype in {"industrial", "warehouse"}:
        return "teknoloji"
    if btype in {"commercial", "retail"}:
        return "ticaret"

    # Son çare: isim eşleştirmesi (name zaten fold'lanmış, kurallar da)
    for category, keywords in BUILDING_CATEGORY_RULES:
        for kw in keywords:
            if kw in name:
                return category

    return "diger"


def classify_poi(tags: dict) -> tuple[str, str]:
    """POI için (kategori, label) döner."""
    for key in ("amenity", "shop", "leisure", "public_transport", "highway"):
        val = tags.get(key)
        if val and val in POI_CATEGORY_MAP:
            return POI_CATEGORY_MAP[val]
    return ("diger", tags.get("amenity") or tags.get("shop") or "POI")


# ---------------------------------------------------------------------------
# Geometri yardımcıları
# ---------------------------------------------------------------------------
def way_to_polygon(geometry: list) -> Polygon | None:
    coords = [(p["lon"], p["lat"]) for p in geometry]
    if len(coords) < 3:
        return None
    if coords[0] != coords[-1]:
        coords.append(coords[0])
    if len(coords) < 4:
        return None
    try:
        poly = Polygon(coords)
        if not poly.is_valid:
            poly = poly.buffer(0)
        return poly if poly.is_valid and not poly.is_empty else None
    except Exception:
        return None


def way_to_linestring(geometry: list) -> LineString | None:
    coords = [(p["lon"], p["lat"]) for p in geometry]
    if len(coords) < 2:
        return None
    try:
        return LineString(coords)
    except Exception:
        return None


def calc_area_m2(gdf: gpd.GeoDataFrame) -> pd.Series:
    """UTM 36N'ye projekte edip m² alan hesaplar."""
    return gdf.to_crs(epsg=32636).geometry.area


def calc_length_m(gdf: gpd.GeoDataFrame) -> pd.Series:
    """UTM 36N'ye projekte edip m uzunluk hesaplar."""
    return gdf.to_crs(epsg=32636).geometry.length


# ---------------------------------------------------------------------------
# Ana iş akışı
# ---------------------------------------------------------------------------
def main() -> None:
    print("=" * 72)
    print("🏭 ÜRETİM: 01_osm_cek.py")
    print(f"   Çıktı: {GPKG_PATH}")
    print("=" * 72)

    # ---- Stage 0: Kampüs geometrisi + BBOX ----
    print("\n📍 Stage 0 — Kampüs polygonu ve BBOX tespiti")
    q_campus = f"""
    [out:json][timeout:25];
    way({CAMPUS_OSM_WAY_ID});
    out geom tags;
    """
    data = overpass_query(q_campus)
    ways = [e for e in data.get("elements", []) if e["type"] == "way"]
    if not ways:
        raise RuntimeError(f"way({CAMPUS_OSM_WAY_ID}) bulunamadı.")
    w = ways[0]
    campus_geom = w.get("geometry", [])
    campus_tags = w.get("tags", {})

    campus_poly = way_to_polygon(campus_geom)
    if campus_poly is None:
        raise RuntimeError("Kampüs geometrisi polygon'a dönüştürülemedi.")

    lats = [p["lat"] for p in campus_geom]
    lons = [p["lon"] for p in campus_geom]
    lat_min, lat_max = min(lats) - MARGIN_DEG, max(lats) + MARGIN_DEG
    lon_min, lon_max = min(lons) - MARGIN_DEG, max(lons) + MARGIN_DEG
    bbox = f"{lat_min},{lon_min},{lat_max},{lon_max}"

    print(f"   ✅ Kampüs: {campus_tags.get('name', '(isimsiz)')}")
    print(f"   BBOX: {bbox}")

    # Kampüs sınırı GeoDataFrame
    sinir_gdf = gpd.GeoDataFrame(
        {
            "name": [campus_tags.get("name", "Konuralp Yerleşkesi")],
            "osm_id": [CAMPUS_OSM_WAY_ID],
            "source": ["OSM way"],
        },
        geometry=[campus_poly],
        crs="EPSG:4326",
    )
    sinir_gdf["area_ha"] = calc_area_m2(sinir_gdf) / 10_000  # hektar

    # ---- Stage 1: Binalar ----
    print("\n🏢 Stage 1 — Binalar")
    q_bld = f"""
    [out:json][timeout:60];
    (way["building"]({bbox}););
    out geom tags;
    """
    data = overpass_query(q_bld)
    rows = []
    geoms = []
    for e in data.get("elements", []):
        if e["type"] != "way":
            continue
        tags = e.get("tags", {})
        poly = way_to_polygon(e.get("geometry", []))
        if poly is None:
            continue
        rows.append({
            "osm_id": e["id"],
            "name": tags.get("name", ""),
            "building_type": tags.get("building", ""),
            "amenity": tags.get("amenity", ""),
            "kategori": classify_building(tags),
        })
        geoms.append(poly)

    binalar_gdf = gpd.GeoDataFrame(rows, geometry=geoms, crs="EPSG:4326")
    binalar_gdf["alan_m2"] = calc_area_m2(binalar_gdf).round(1)

    # Kampüs dışı binaları temizle (margin nedeniyle sızmış olabilir)
    binalar_gdf = binalar_gdf[binalar_gdf.intersects(campus_poly)].reset_index(drop=True)

    print(f"   ✅ {len(binalar_gdf)} bina (kampüs sınırı içinde)")
    print("   Kategori dağılımı:")
    for cat, cnt in binalar_gdf["kategori"].value_counts().items():
        print(f"      • {cat}: {cnt}")

    # ---- Stage 2: POI noktaları ----
    print("\n📌 Stage 2 — POI noktaları")
    q_poi = f"""
    [out:json][timeout:60];
    (
      node["amenity"]({bbox});
      node["shop"]({bbox});
      node["leisure"]({bbox});
      node["public_transport"]({bbox});
      node["highway"="bus_stop"]({bbox});
    );
    out;
    """
    data = overpass_query(q_poi)
    rows = []
    geoms = []
    for e in data.get("elements", []):
        if e["type"] != "node":
            continue
        tags = e.get("tags", {})
        kategori, label = classify_poi(tags)
        rows.append({
            "osm_id": e["id"],
            "name": tags.get("name", ""),
            "kategori": kategori,
            "tip": label,
            "amenity": tags.get("amenity", ""),
            "shop": tags.get("shop", ""),
            "leisure": tags.get("leisure", ""),
        })
        geoms.append(Point(e["lon"], e["lat"]))

    poi_gdf = gpd.GeoDataFrame(rows, geometry=geoms, crs="EPSG:4326")

    # Sadece kampüs içi + 100 m margin
    campus_buffer = (
        gpd.GeoSeries([campus_poly], crs="EPSG:4326")
        .to_crs(epsg=32636).buffer(100).to_crs(epsg=4326).iloc[0]
    )
    poi_gdf = poi_gdf[poi_gdf.intersects(campus_buffer)].reset_index(drop=True)

    print(f"   ✅ {len(poi_gdf)} POI (kampüs + 100 m margin)")
    print("   Kategori dağılımı:")
    for cat, cnt in poi_gdf["kategori"].value_counts().items():
        print(f"      • {cat}: {cnt}")

    # ---- Stage 3: Yollar ----
    print("\n🛣️  Stage 3 — Yollar")
    q_road = f"""
    [out:json][timeout:60];
    (way["highway"]({bbox}););
    out geom tags;
    """
    data = overpass_query(q_road)
    rows = []
    geoms = []
    for e in data.get("elements", []):
        if e["type"] != "way":
            continue
        tags = e.get("tags", {})
        line = way_to_linestring(e.get("geometry", []))
        if line is None:
            continue
        rows.append({
            "osm_id": e["id"],
            "name": tags.get("name", ""),
            "highway_type": tags.get("highway", ""),
            "oneway": tags.get("oneway", "no"),
            "surface": tags.get("surface", ""),
        })
        geoms.append(line)

    yollar_gdf = gpd.GeoDataFrame(rows, geometry=geoms, crs="EPSG:4326")
    yollar_gdf["uzunluk_m"] = calc_length_m(yollar_gdf).round(1)

    # Sadece kampüs + 50 m margin içine kalanlar
    road_buffer = (
        gpd.GeoSeries([campus_poly], crs="EPSG:4326")
        .to_crs(epsg=32636).buffer(50).to_crs(epsg=4326).iloc[0]
    )
    yollar_gdf = yollar_gdf[yollar_gdf.intersects(road_buffer)].reset_index(drop=True)

    print(f"   ✅ {len(yollar_gdf)} yol segmenti")

    # ---- Stage 4: Yaya ağı (network analizi için) ----
    print("\n🚶 Stage 4 — Yaya ağı")
    yaya_gdf = yollar_gdf[yollar_gdf["highway_type"].isin(YAYA_AG_TIPLERI)].copy().reset_index(drop=True)
    print(f"   ✅ {len(yaya_gdf)} yaya segmenti ({', '.join(YAYA_AG_TIPLERI)})")

    # ---- Stage 5: GeoPackage yazma ----
    print("\n💾 Stage 5 — GeoPackage yazılıyor")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    if GPKG_PATH.exists():
        GPKG_PATH.unlink()

    sinir_gdf.to_file(GPKG_PATH, layer="kampus_sinir", driver="GPKG")
    binalar_gdf.to_file(GPKG_PATH, layer="binalar", driver="GPKG")
    poi_gdf.to_file(GPKG_PATH, layer="poi_noktalari", driver="GPKG")
    yollar_gdf.to_file(GPKG_PATH, layer="yollar", driver="GPKG")
    yaya_gdf.to_file(GPKG_PATH, layer="yaya_ag", driver="GPKG")

    print(f"   ✅ {GPKG_PATH.resolve()}")
    size_mb = GPKG_PATH.stat().st_size / 1024 / 1024
    print(f"   Dosya boyutu: {size_mb:.2f} MB")

    # ---- Özet ----
    print("\n" + "=" * 72)
    print("✅ ÜRETİM TAMAMLANDI")
    print(f"   kampus_sinir   : 1 polygon ({sinir_gdf['area_ha'].iloc[0]:.2f} ha)")
    print(f"   binalar        : {len(binalar_gdf)}")
    print(f"   poi_noktalari  : {len(poi_gdf)}")
    print(f"   yollar         : {len(yollar_gdf)}")
    print(f"   yaya_ag        : {len(yaya_gdf)}")
    print(f"   CRS            : EPSG:4326 (WGS84)")
    print("=" * 72)


if __name__ == "__main__":
    main()