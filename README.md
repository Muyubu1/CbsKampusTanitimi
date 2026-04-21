# Konuralp Kampüs CBS Projesi

Düzce Üniversitesi BM461 Coğrafi Bilgi Sistemleri dersi için 
Konuralp Kampüsü'nün sosyal dinamiklerini ve kampüs rehberini 
analiz eden bir CBS projesi.

## Yapı

- `scripts/` — Python veri hazırlama scriptleri
- `output/` — QGIS için üretilen dosyalar (arkadaşın indireceği klasör)
- `data/` — Ara ürünler (git'e alınmaz, .gitignore)
- `docs/` — Rapor ve sunum

## Kurulum

conda create -n cbs python=3.11 -y
conda activate cbs
conda install -c conda-forge geopandas shapely pandas fiona pyogrio -y
pip install requests

## Kullanım

python scripts/01_osm_cek.py

Detaylı kullanım için `output/KULLANIM_KILAVUZU.md` dosyasına bak 
(henüz hazırlanıyor).
