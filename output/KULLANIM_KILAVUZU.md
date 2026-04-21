# 📖 Kullanım Kılavuzu

**Konuralp Kampüs CBS Projesi — QGIS Tarafı**

Bu kılavuz, projenin veri tarafı bittikten sonra QGIS'te harita üretecek kişiye yöneliktir. Windows 10/11 + QGIS 3.44 için yazılmıştır; macOS/Linux'ta da benzer yol takip edilebilir.

**Toplam süre:** Yaklaşık 2–3 saat (acele etmezsen).

---

## 🎯 Sen ne yapacaksın?

Hazır veriyi QGIS'e yükle → stilleri yükle → istediğin gibi özelleştir → birkaç analiz çalıştır → Print Layout ile PDF/PNG çıktı al. **Python kurmana, kod çalıştırmana gerek yok.** Her şey `output/` klasöründe hazır.

---

## 📁 Ne alacaksın?

```
output/
├── kampus.gpkg                     ← Ana dosya (7 katman)
├── poi_yogunluk.csv                ← Yoğunluk verisi (Join için)
├── bina_doluluk.csv                ← Bina doluluk % (Join için)
├── gozlem_formu.csv                ← Metodoloji belgesi (rapor için)
└── stiller/
    ├── kampus_sinir.qml
    ├── binalar.qml
    ├── poi_noktalari.qml
    ├── poi_zenginlestirilmis.qml
    ├── bina_doluluk.qml
    ├── yollar.qml
    └── yaya_ag.qml
```

### GeoPackage içindeki 7 katman

| Katman | Tür | İçerik |
|--------|-----|--------|
| `kampus_sinir` | Polygon | Konuralp Yerleşkesi sınırı (88.68 ha) |
| `binalar` | Polygon | 44 bina, kategori sütunlu |
| `poi_noktalari` | Point | 34 POI (OSM ham) |
| `yollar` | LineString | 168 yol segmenti + uzunluk |
| `yaya_ag` | LineString | 32 yaya/patika segmenti (network için) |
| `poi_zenginlestirilmis` | Point | POI + 4 zamanlı yoğunluk skoru |
| `bina_doluluk` | Polygon | Binalar + günlük doluluk yüzdesi |

---

## 1️⃣ Projeyi Başlat

1. QGIS'i aç.
2. Menüden **Project → New** (boş bir proje başlasın).
3. **Project → Properties → CRS** ile koordinat sistemi: `EPSG:4326 - WGS 84`. (Veriler zaten bu CRS'de; Türkiye için UTM 36N / EPSG:32636'ya dönüştürmek ileri adım.)

---

## 2️⃣ Uydu Altlığı Ekle (Google Satellite)

Kampüsü gerçekçi göstermek için uydu görüntüsü altlığı kullanacağız. QGIS 3.44 ile yerleşik bir seçenek:

1. Sol paneldeki **Browser**'da **XYZ Tiles** başlığını bul.
2. Üzerine sağ tık → **New Connection**.
3. Aç kutuyu doldur:
   - **Name:** `Google Satellite`
   - **URL:** `https://mt1.google.com/vt/lyrs=s&x={x}&y={y}&z={z}`
   - **Max zoom:** 19
4. **OK** → Browser'da yeni bir **Google Satellite** girişi oluşur.
5. Çift tık → harita tuvaline yüklenir.

> 💡 **Alternatif:** Tile yüklemeyen bir ortam ise **OpenStreetMap** varsayılan olarak gelir (XYZ Tiles altında). O da çalışır.

---

## 3️⃣ Katmanları Yükle

1. `output/kampus.gpkg` dosyasını **Finder/Dosya Gezgini**'nden **Layers** paneline sürükleyerek bırak.
2. QGIS "Select Items to Add" diye bir pencere açar — **Select All** → **Add Layers**.
3. 7 katman birden gelir. Katman sıralamasını doğru yap (yukarı sürükle):

```
En üstte:  poi_zenginlestirilmis   (noktalar görünsün)
           poi_noktalari           (yedek — isterse gizle)
           yaya_ag
           yollar
           binalar (VEYA bina_doluluk)
En altta:  kampus_sinir
           Google Satellite
```

> 💡 **İpucu:** `binalar` ve `bina_doluluk` aynı geometriye sahip ama farklı amaçla kullanılır. Klasik harita için `binalar` kullan, doluluk analizi haritası için `bina_doluluk`. İkisi aynı anda açıksa biri görünsün, biri gizlensin (göz simgesi).

---

## 4️⃣ Stilleri Yükle

Her katmana hazırlanmış stil (.qml) dosyasını yükle:

1. **Layers** panelinde `kampus_sinir` katmanına sağ tık → **Properties** → **Symbology** sekmesi.
2. Pencerenin **sol alt köşesinde** `Style` butonu → **Load Style...**
3. Dosya seçici aç → `output/stiller/kampus_sinir.qml` dosyasını seç → **Load Style**.
4. **OK** → kampüs sınırı sarımsı arka plan + turuncu kesikli kenar olarak görünür.

Aynı işlemi her katmana tekrarla:

| Katman | Stil dosyası |
|--------|-------------|
| `kampus_sinir` | `kampus_sinir.qml` |
| `binalar` | `binalar.qml` |
| `poi_noktalari` | `poi_noktalari.qml` |
| `poi_zenginlestirilmis` | `poi_zenginlestirilmis.qml` |
| `bina_doluluk` | `bina_doluluk.qml` |
| `yollar` | `yollar.qml` |
| `yaya_ag` | `yaya_ag.qml` |

> ⚠️ **Stil yüklenmezse** (QGIS sürüm farkı olabilir): Panik yok. Symbology panelinde manuel yapabilirsin:
> - `binalar` → **Categorized** seç, `Value: kategori`, **Classify** butonu → 13 kategori otomatik gelir, renkleri istediğin gibi ayarla.
> - `bina_doluluk` → **Graduated** seç, `Value: doluluk_yuzde`, 5 sınıf + yeşil→kırmızı gradient.
> - Yusuf'a haber ver, kılavuz güncellenir.

---

## 5️⃣ Etiketleri Aç (zaten QML'de tanımlı)

QML dosyaları zaten etiket ayarlarını içeriyor, ama tekrar kontrol et:

1. Katmana sağ tık → **Properties** → **Labels** sekmesi.
2. Üstteki dropdown'da **Single labels** seçili olmalı.
3. **Value: name** yazıyor olmalı.
4. **Text** sekmesi → font boyutu ve rengi uygun mu?
5. **Buffer** sekmesi → beyaz halka açık olmalı (küçük font'lar arka planda kaybolmasın).

Etiketler harita yoğun olduğunda üst üste bindirirse:
- **Rendering** sekmesi → **Show label** under certain scale ayarı (zoom seviyesi).
- Veya **Placement** → **Optimal** seç (QGIS yer bulsun).

---

## 6️⃣ CSV'leri Bağla (Join İşlemi — Hafta 3 + Hafta 6)

Hocanın öğrettiği **Join** adımı — dışarıdan gelen CSV'yi katman özniteliklerine ekleme:

### 6.1 Bina doluluk CSV'yi katmana bağla

1. **Layers** paneli altında (veya Data Source Manager ile) `bina_doluluk.csv`'yi projeye ekle:
   - **Layer → Add Layer → Add Delimited Text Layer**
   - File name: `output/bina_doluluk.csv`
   - **No geometry (attribute only table)** seç → **Add** → **Close**.
2. `bina_doluluk` katmanına (polygon olan) sağ tık → **Properties** → **Joins**.
3. **Yeşil + butonu**:
   - **Join layer:** `bina_doluluk` (CSV)
   - **Join field:** `osm_id`
   - **Target field:** `osm_id`
   - **Custom field name prefix:** boş bırak (veya `csv_`)
   - **OK**.
4. Artık binalara tıklayınca CSV'den gelen `doluluk_yuzde` de görünür.

> Not: Aslında `bina_doluluk` GPKG katmanında bu sütun zaten var. Join adımını **eğitim amaçlı** yapıyorsun — hocaya "Join tekniğini uyguladık" gösterebilesin.

### 6.2 POI yoğunluk CSV'yi bağla (daha anlamlı)

Aynı adım `poi_noktalari` katmanı için:
- Hedef: `poi_noktalari` (GPKG)
- Join: `poi_yogunluk.csv` → `osm_id`

Bu Join **senin inşa ettiğin hikayenin omurgası** — "OSM konum verisi + saha gözlem yoğunluğu = heatmap temeli".

---

## 7️⃣ Expression Builder Filtreleri (Hafta 3)

QGIS'in filtre diline örnek sorgular — katmana sağ tık → **Filter...** ile uygulanır:

### Sadece akademik binaları göster
```
"kategori" = 'akademik'
```

### Öğle saatinde yoğun POI'ler
```
"yog_ogle" >= 8
```

### Kampüs sınırı içindeki otobüs durakları
```
"amenity" = 'bus_stop' AND "kategori" = 'ulasim'
```

### Yaya yolları + 100 m'den uzun olanlar
```
"highway_type" IN ('footway', 'path', 'pedestrian') AND "uzunluk_m" > 100
```

Bunları raporda ve sunumda **"Expression Builder ile şu sorguları çalıştırdık"** diye gösterebilirsin.

---

## 8️⃣ Heatmap Üret (Hafta 5)

Kampüsün nabzını ısı haritasıyla görselleştirme:

1. `poi_zenginlestirilmis` katmanına sağ tık → **Duplicate Layer**. Adını `heatmap_ogle` yap.
2. Bu kopyaya sağ tık → **Properties** → **Symbology**.
3. En üstteki **Symbol type** dropdown'ını **Heatmap** yap.
4. **Color ramp:** `Magma` veya `Viridis` (ikisi de güzel).
5. **Radius:** 25 mm (kampüs ölçeği için ideal).
6. **Weight from field:** `yog_ogle` ← **bu adım kritik!** Yoğunluk skoru ağırlık olarak kullanılır.
7. **Apply** → kampüs ısı haritası açılır.

Aynı işlemi **4 farklı saat için** tekrarla (`yog_sabah`, `yog_ikindi`, `yog_aksam`). 4 ayrı heatmap katmanı oluşur. İstediğin zaman göz simgesiyle göster/gizle.

**Sunumda etkili gösterim:** 4 heatmap'i 2×2 grid olarak Print Layout'a koy → kampüsün saat saat değişen ritmi tek bakışta görünür.

---

## 9️⃣ Network Analizi — En Kısa Yol (Hafta 5)

Kütüphane'den Mühendislik Fakültesi'ne yaya yolu hesabı:

1. **Processing Toolbox** (menü: Processing → Toolbox).
2. Arama kutusuna `Shortest path` yaz → **Shortest path (point to point)**'ı aç.
3. Parametreler:
   - **Vector layer representing network:** `yaya_ag`
   - **Path type to calculate:** Shortest
   - **Start point:** Haritada kütüphane binası üzerine tıkla (`...`)
   - **End point:** Mühendislik Fakültesi B Blok üzerine tıkla
   - **Shortest path:** `[Create temporary layer]`
4. **Run** → yeni bir katman ekler (mavi çizgi). Harita üzerinde gösterir.

Uzunluk öznitelikleri tablosunda. Raporda "yaya yolu ile X metre" diye yazarsın.

---

## 🔟 Print Layout — A3 Harita Çıktısı (Hafta 6)

### 10.1 Yeni Layout oluştur

1. **Project → New Print Layout** → ad: `kampus_anahaa_harita` → **OK**.
2. Açılan layout penceresinde sol üstte **Add Map** aracı (🗺 simgesi) → haritanın geleceği dikdörtgeni çiz.
3. Layout sayfa boyutu: Sağ panel → **Composition** → Page size: **A3 Landscape**.

### 10.2 Harita Öğeleri Ekle

Sol kenardaki araç butonlarıyla:

| Araç | Açıklama |
|------|---------|
| **Add Label** | Başlık: "Konuralp Kampüs Sosyal Dinamik Haritası" |
| **Add Legend** | Kategoriler ve yollar otomatik listelenir |
| **Add Scale Bar** | Ölçek çubuğu |
| **Add North Arrow** | Kuzey oku |
| **Add Image** | Düzce Üniversitesi logosu (internetten indir) |

Alt bilgi: "Kaynak: OpenStreetMap + Saha Gözlemi 2026 | Yusuf Bulut & Takım"

### 10.3 Dışa Aktar

- **Layout → Export as PDF** → `kampus_harita.pdf`
- **Layout → Export as Image** → PNG 300 DPI (sunum için)

---

## 1️⃣1️⃣ İkinci Harita — Bina Doluluk Analizi

Bu Hocanın Hafta 6 **Türkiye Fasülye Üretim Haritası** örneğinin birebir karşılığı:

1. Layers panelde `bina_doluluk` katmanını görünür yap, `binalar`'ı gizle.
2. Stili zaten yüklenmiş (`bina_doluluk.qml`) → 5 renk skalası + etiket.
3. Yeni Print Layout oluştur → `kampus_doluluk_analizi`.
4. Harita + lejant + başlık ekle.
5. Başlık önerisi: "Bina Kullanım Yoğunluğu — Saha Gözlemi Verileri"

---

## 1️⃣2️⃣ Atlas (Hafta 4 — Bonus)

Hoca Atlas öğretti ama zorunlu değil. Yapacaksan:

1. Kampüs sınırını grid'e böl (Vector → Research Tools → Create Grid, 200×200 m).
2. Print Layout'ta **Atlas** sekmesi → Coverage layer: grid katmanı.
3. Her grid hücresi için ayrı sayfa üretir.

---

## 🔧 Sık Karşılaşılan Sorunlar

### Stil yüklenmiyor, hata veriyor
QGIS sürüm farkı. Yusuf'a haber ver, alt versiyona uygun QML hazırlasın. **Bu arada manuel Categorized Symbology ile aynı sonucu alırsın** (5 dakika, zor değil).

### Türkçe karakterler bozuk görünüyor
Katmana sağ tık → **Properties** → **General** → **Data source encoding** → `UTF-8` yap. CSV bağlarken de Add Delimited Text Layer penceresinde **Encoding: UTF-8**.

### Uydu altlığı yüklenmiyor (boş gri ekran)
1. Çevrimiçi olduğunu doğrula.
2. XYZ Tiles bağlantı URL'sini kontrol et (tırnak/karakter hatası olmasın).
3. Başka bir kaynak dene (OpenStreetMap XYZ).

### Katmanlar göründü ama yanlış yerde
CRS uyumsuzluğu. **Project CRS** ile katman CRS aynı olmalı. Aşağı sağda CRS gösteriyor (örn. `EPSG:4326`) — tüm katmanlar aynı olmalı. Farklıysa **Project → Properties → CRS**'den ayarla.

### Join çalışmıyor
- Join field ve Target field **tam aynı isimde** olmalı (büyük/küçük harf duyarlı).
- CSV'de osm_id sayı olarak okunuyor mu? Add Delimited Text Layer'da **Field types: Detect field types** işaretli olmalı.

---

## ✅ Final Kontrol Listesi

Hocaya teslimden önce kontrol et:

- [ ] 7 katmanın hepsi QGIS'te görünüyor
- [ ] Stiller yüklendi, renkler doğru
- [ ] En az 1 Join işlemi yapıldı (rapor için)
- [ ] En az 1 Expression filtre uygulandı ve ekran görüntüsü alındı
- [ ] Heatmap üretildi (en az 1 zaman dilimi)
- [ ] Network analizi çalıştı (en az 1 rota)
- [ ] Ana harita (A3) PDF olarak dışa aktarıldı
- [ ] Bina doluluk haritası (A3) PDF olarak dışa aktarıldı
- [ ] Başlık, lejant, ölçek, kuzey oku her haritada var

---

## 📚 Ders Haftalarının Bu Projede Kullanımı

Raporda ve sunumda bunları vurgula:

| Hafta | Konu | Projede Kullanım |
|-------|------|-----------------|
| 1 | CBS temelleri | Giriş bölümü |
| 2 | Vektör katmanları, GeoPackage | `kampus.gpkg` — 7 katman hepsi vektör |
| 3 | Tablo düzenleme, Expression Builder | Kategori filtreleri |
| 4 | Pafta, Coğrafi Referanslama | (Opsiyonel) Atlas çıktısı |
| 5 | Raster, Network, Heatmap | Heatmap + Shortest Path |
| 6 | Print Layout, Join, Graduated Colors | A3 harita + Bina doluluk Join |

**Hocanın öğrettiği her tekniği bir yerde kullandık.** Sunum savunmasında tek tek işaret edebilirsin.

---

## 🆘 Takıldıysan

Yusuf'a sor. Ekran görüntüsü + sorun açıklaması ile hızlı çözüm. QGIS'in içinde "Browse, tıkla, uygula" mantığına alışmış biri için proje bitirme süresi ~2 saat.

İyi çalışmalar! 🎯
