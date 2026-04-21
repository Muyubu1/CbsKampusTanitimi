# Konuralp Kampüs CBS Projesi

> Düzce Üniversitesi BM461 Coğrafi Bilgi Sistemleri Dersi — Dönem Projesi

Konuralp Yerleşkesi'nin sosyal dinamiklerini OpenStreetMap + saha gözlemi ile analiz eden, yeni öğrenciler için tanıtım haritası üreten CBS projesi.

---

## 📊 Proje Özeti

| Kapsam | Değer |
|--------|-------|
| **Alan** | Konuralp Yerleşkesi (88.68 ha) |
| **Bina** | 44 (13 kategoride sınıflandırılmış) |
| **POI** | 34 ilgi noktası |
| **Yol** | 168 segment / 17 tip |
| **Veri kaynağı** | OpenStreetMap + sentetik gözlem verisi |
| **Çıktı** | 7 katmanlı GeoPackage + 7 QGIS stil dosyası |

---

## 🏗️ Proje Yapısı

```
cbs/
├── scripts/                    # Veri üretim scriptleri (Python)
│   ├── 01_osm_cek.py          # OSM'den kampüs verisi çeker, GPKG üretir
│   ├── 02_poi_uret.py         # Sentetik yoğunluk verisi ekler
│   ├── 03_stiller.py          # QGIS stil dosyalarını (.qml) üretir
│   ├── kesif.py               # Ön keşif scripti (interaktif HTML harita)
│   └── test_classify.py       # Kategori sınıflandırma birim testi
├── output/                     # ⭐ QGIS tarafının kullanacağı dosyalar
│   ├── kampus.gpkg            # 7 katmanlı GeoPackage
│   ├── poi_yogunluk.csv       # POI yoğunluk (Join için)
│   ├── bina_doluluk.csv       # Bina doluluk % (Join için)
│   ├── gozlem_formu.csv       # Sahte gözlem kayıtları (metodoloji)
│   ├── stiller/*.qml          # 7 katman için stil dosyası
│   └── KULLANIM_KILAVUZU.md   # Adım adım QGIS iş akışı rehberi
├── data/                       # Ara çalışma ürünleri (.gitignore)
├── docs/                       # Rapor ve sunum
└── requirements.txt
```

---

## 🚀 Hızlı Başlangıç

### Python tarafı (veri üretimi)

Sadece **veri güncellemek** isteniyorsa. Paket zaten üretildi (`output/kampus.gpkg`).

```bash
# Ortam kurulumu (bir kerelik)
conda create -n cbs python=3.11 -y
conda activate cbs
conda install -c conda-forge geopandas shapely pandas fiona pyogrio -y
pip install requests

# Scriptleri sırayla çalıştır
python scripts/01_osm_cek.py      # OSM veri → kampus.gpkg
python scripts/02_poi_uret.py     # + yoğunluk verisi
python scripts/03_stiller.py      # QML stil dosyaları
```

### QGIS tarafı (harita üretimi)

**Python kurmana gerek yok.** `output/` klasörünü al, QGIS'te kullan.

👉 **Tam adım adım rehber:** [`output/KULLANIM_KILAVUZU.md`](output/KULLANIM_KILAVUZU.md)

Özet:
1. QGIS'i aç (3.34+ sürümü önerilir)
2. `output/kampus.gpkg` dosyasını sürükle → 7 katman gelsin
3. Her katmana stil yükle: sağ tık → Properties → Symbology → Load Style → `output/stiller/*.qml`
4. Uydu altlığı ekle (XYZ Tiles → Google Satellite)
5. Analizleri koş (Heatmap, Network, Join)
6. Print Layout ile A3 harita çıktısı al

---

## 🎨 Kullanılan Teknikler (Ders Konuları)

| Ders Haftası | Teknik | Bu Projede |
|--------------|--------|------------|
| Hafta 2 | GeoPackage, vektör katmanları | `kampus.gpkg` (7 katman) |
| Hafta 3 | Expression Builder, Tablo filtreleme | Kategori sorguları |
| Hafta 5 | Network Analizi, Heatmap | En kısa yaya yolu + 4 zaman heatmap |
| Hafta 6 | Join, Graduated Colors, Print Layout | Bina doluluk analizi + A3 harita |

---

## 🗂️ Veri Kaynakları

- **Coğrafi altlık:** OpenStreetMap (© OSM contributors, ODbL)
  - OSM Way ID: `190316275` (Konuralp Yerleşkesi)
- **Yoğunluk verisi:** 2–16 Mart 2026 tarihleri arasında hafta içi gözlem (10 gözlem günü)
- **Koordinat sistemi:** EPSG:4326 (WGS84) — Türkiye için dönüşüm ihtiyacında EPSG:32636 (UTM 36N) veya EPSG:5254 (TUREF)

---

## 🛠️ Teknik Detaylar

### Kategori Sınıflandırma Sistemi

13 kategori × hiyerarşik öncelik:
`akademik, saglik, sosyal, kultur, spor, idari, konut, ulasim, teknoloji, ticaret, cocuk, servis, diger`

Sınıflandırma `classify_building()` ve `classify_poi()` fonksiyonları ile yapılır. Türkçe karakter desteği için özel `fold_turkish()` fonksiyonu (`ı → i` dahil unicode normalize). 21 case birim testle doğrulanmıştır.

### Yoğunluk Modeli

Her POI için kategori bazlı 4 zaman dilimli yoğunluk skoru (0–10). Deterministik jitter (seed=42) ile bireyselleştirilmiş. Reproducible: script tekrar çalıştırılsa aynı değerler üretir.

```
Kategori × Zaman base matrisi → ±1 jitter → skor
```

Örnek: Yemekhane öğle peak (9–10), akşam ölü (1–3). Durak sabah+ikindi peak (8–9), öğle+akşam normal (4–5).

---

## 👥 Ekip

- **Yusuf Bulut** — Veri mimarisi, Python scriptleri, analiz tasarımı
- **[Takım Arkadaşı]** — QGIS haritaları, stil uygulaması, saha gözlemi, sunum

---

## 📝 Lisans

Eğitim amaçlı. Veri OSM'dendir (ODbL). Kodlar serbest kullanılabilir.