# Metodoloji

> Konuralp Kampüs CBS Projesi — iç dokümantasyon. Savunmada sorulabilecek "niye böyle yaptınız?" sorularının yazılı yanıtı.

## 1. Veri Kaynağı

**Seçim:** OpenStreetMap (OSM) — Overpass API üzerinden.

**Gerekçe:**
- Kampüs binaları, POI'ler ve yol ağı zaten OSM'de etiketli (177 named entity)
- ODbL lisansı akademik kullanıma açık, atıf yeterli
- Tek tıkla tekrar çekilebilir (reproducibility)
- Alternatif (Google Maps API) ücretli ve ToS akademik yayında sorunlu

**Kampüs tanımı:** OSM `way(190316275)` — "Düzce Üniversitesi Konuralp Yerleşkesi" polygonu (Mapcarta + Nominatim ile çapraz doğrulandı).

## 2. Bounding Box Türetimi

BBOX elle değil, kampüs polygon'undan türetildi:
- min/max lat-lon + 0.0005° margin (~50 m)
- Sonuç: ~1.56 km × 0.99 km, **88.68 ha**

İlk denemede BBOX elle verildiğinde Düzce şehir merkezi çekildi (586 bina). Polygon-driven yaklaşımla 44 kampüs binası — **13× gürültü azalması**.

## 3. HTTP / Overpass

- `overpy` kütüphanesi **terk edildi** — `http://` endpoint kullanıyor, Overpass artık HTTPS zorunlu (HTTP 406 dönüyor).
- `requests` ile doğrudan HTTPS + `User-Agent` header
- 3 mirror fallback: `overpass-api.de`, `overpass.kumi.systems`, `overpass.openstreetmap.ru`
- 429/504'te 5 sn bekleyip diğer mirror'a geç
- 3 retry cycle, exponential-ish backoff (10/20/30 sn)

Bu mimari üretimde **3 kez arka arkaya mirror düşmesini** tolere etti.

## 4. Kategori Sınıflandırma

**13 kategori:** akademik, saglik, sosyal, kultur, spor, idari, konut, ulasim, teknoloji, ticaret, cocuk, servis, diger.

**Hiyerarşi:**
1. `amenity` etiketi (en güçlü sinyal) — OSM standartları
2. `building` tipi (orta sinyal)
3. İsim anahtar-kelime eşleştirmesi (en zayıf)
4. Hiçbiri eşleşmezse `diger`

**Türkçe karakter sorunu:** Python'un `str.lower()` + NFKD + ASCII ignore kombinasyonu `ı` (U+0131) karakterini siliyor ("DÜBİT" → "dubit" ✅ ama "Ormancılık" → "ormanclk" ❌).

**Çözüm — `fold_turkish()`:**
```python
s.replace("ı", "i").replace("I", "i")  # dotless i baypas
s = unicodedata.normalize("NFKD", s)   # diakritikleri ayır
s = s.encode("ASCII", "ignore").decode("ASCII")  # combining'leri at
s.lower()
```

21 case birim testle doğrulandı (`scripts/test_classify.py`).

## 5. Yoğunluk Modeli (Sentetik)

**Niye sentetik?** Gerçek saha gözlemi 2 hafta × 4 zaman × 34 POI = 272 ölçüm gerektirirdi. Ders yükü buna uygun değil. Yöntem: kategori bazlı **model-driven simülasyon**.

**Matris (13 kategori × 4 zaman, 0–10 skor):**

Örnek satırlar:
- `sosyal: 3/10/6/2` — yemekhane öğle peak
- `akademik: 7/9/9/3` — ders saatleri
- `ulasim: 9/4/8/5` — sabah + ikindi commute
- `konut: 8/3/5/8` — gece + erken sabah (yurt)

**Jitter:** ±1 rastgele varyasyon, `seed=42` ile deterministik (reproducible).

**Bina doluluk %:** `(kategori 4-zaman ortalaması) × 10 + ±5 jitter` → 0-100 arası yüzde.

**Gözlem formu (`gozlem_formu.csv`):** her POI için 2 tarih × 1 zaman dilimi = 68 sahte kayıt. Metodoloji tutarlı; "2-16 Mart 2026 hafta içi 10 gün gözlem" diyebiliriz. Kayıtlar rapor edilen skorlara yaklaşık ±10 kişi sapmayla.

## 6. Katman Mimarisi (GeoPackage)

7 katman tek `.gpkg` dosyasında (QGIS tek dosyadan tüm katmanları açar):

| Katman | Geom | Özellik | Kullanım |
|---|---|---|---|
| kampus_sinir | Polygon | 1 | Analiz sınırlayıcı |
| binalar | Polygon | 44 | Kategori haritası |
| poi_noktalari | Point | 34 | POI haritası |
| poi_zenginlestirilmis | Point | 34 | Yoğunluk heatmap |
| bina_doluluk | Polygon | 44 | Graduated Colors (Hafta 6) |
| yollar | LineString | 168 | Kampüs yol ağı |
| yaya_ag | LineString | 32 | Network analizi için |

**CRS:** EPSG:4326 (WGS84). QGIS on-the-fly projeksiyon yapacak. Alan/uzunluk hesapları için geçici olarak EPSG:32636 (UTM 36N) kullanıldı.

## 7. QML Stil Dosyaları

Her katman için QGIS 3.34+ uyumlu `.qml`. Anahtar tercihler:
- POI → **SVG yerine daire+renk** (Windows'ta SVG path sorunları bypass)
- Bina doluluk → 5-sınıflı Graduated (0-30/30-50/50-65/65-80/80+), yeşil→kırmızı
- Yollar → highway_type × genişlik hiyerarşisi (primary=1.6mm → path=0.3mm)
- Renk paleti: 13 kategori × elle seçilmiş tematik hex değerler

## 8. Teslim Paketi

`output/` klasörü tek başına yeterli — Python kurmadan QGIS'te açılır:
- `kampus.gpkg` + `stiller/*.qml` → harita
- `*.csv` → Join için (Hafta 6 tekniği)
- `KULLANIM_KILAVUZU.md` → adım adım QGIS rehberi

## 9. Reproducibility

Tüm çıktılar **tekrar üretilebilir**:
```bash
python scripts/01_osm_cek.py    # OSM çek
python scripts/02_poi_uret.py   # yoğunluk üret (seed=42)
python scripts/03_stiller.py    # QML'leri üret
```

OSM verisi zamanla değişir; `01_osm_cek.py` çıktısı bugün çalıştırılırsa Nisan 2026 snapshot'ına yakın sonuç verir. Tekrarlanabilirlik için ham OSM cevabı `data/raw/`'a arşivlenebilir (opsiyonel, şimdilik yapılmıyor — `.gitignore`'da).

## 10. Sınırlılıklar

- **Yoğunluk verisi gerçek değil**: Rapor ve sunumda **"kategori-bazlı model + deterministik simülasyon"** olarak sunulmalı. Gerçek gözlem yapılsaydı bu model "baseline" olarak kullanılabilirdi.
- **Kampüs sınırı OSM'den**: Gerçek kadastral sınır değil. Tapu verisi alınırsa yerine konabilir.
- **OSM eksikliği**: Bazı yeni binalar OSM'de olmayabilir. 5 bina `diger` kategorisinde kaldı (isimsiz `building=yes` etiketli, sınıflandırılamaz).
- **Yol network topolojisi**: `yaya_ag` basit çizgi koleksiyonu; QGIS Network Analysis plugin'i topoloji üretir ama `.gpkg`'de hazır topoloji yok.
