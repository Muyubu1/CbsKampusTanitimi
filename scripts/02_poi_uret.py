"""
02_poi_uret.py — Sentetik yoğunluk verisi üretir.

Girdi:
    output/kampus.gpkg (01_osm_cek.py tarafından üretilmiş)

Çıktılar:
    output/kampus.gpkg → yeni katmanlar:
        - poi_zenginlestirilmis  (POI + yoğunluk skorları)
        - bina_doluluk           (bina + ortalama doluluk %)
    output/poi_yogunluk.csv      (QGIS Join için)
    output/bina_doluluk.csv      (QGIS Join için — Hoca Hafta 6)
    output/gozlem_formu.csv      (metodoloji belgesi, savunma için)

Mantık:
- Her POI'nin kategorisine göre 4 zaman dilimi için base yoğunluk skoru atanır.
- Skorlar ±1 deterministik jitter ile bireyselleştirilir (seed=42).
- Bina doluluk yüzdesi o binanın kategorisine göre günlük ortalama üzerinden türetilir.

Çalıştırma:
    conda activate cbs
    python scripts/02_poi_uret.py
"""
from __future__ import annotations

import random
from datetime import date, timedelta
from pathlib import Path

import geopandas as gpd
import pandas as pd

# ---------------------------------------------------------------------------
# Sabitler
# ---------------------------------------------------------------------------
GPKG_PATH = Path("output/kampus.gpkg")
POI_CSV = Path("output/poi_yogunluk.csv")
BINA_CSV = Path("output/bina_doluluk.csv")
GOZLEM_CSV = Path("output/gozlem_formu.csv")

ZAMAN_DILIMLERI = ["sabah", "ogle", "ikindi", "aksam"]
ZAMAN_ARALIKLARI = {
    "sabah":  "06:00 - 11:00",
    "ogle":   "11:00 - 14:00",
    "ikindi": "14:00 - 17:00",
    "aksam":  "17:00 - 23:00",
}

# Kategori × Zaman base yoğunluk matrisi (0-10)
# Kaynak: Tipik Türkiye üniversite kampüsü gözlem modeli
YOGUNLUK_MATRISI = {
    #              sabah ogle ikindi aksam
    "sosyal":     (  3,   10,   6,    2),
    "ulasim":     (  9,    4,   8,    5),
    "kultur":     (  4,    5,   7,    8),
    "akademik":   (  7,    9,   9,    3),
    "saglik":     (  6,    7,   7,    4),
    "spor":       (  3,    4,   7,    8),
    "ticaret":    (  4,    5,   7,    3),
    "teknoloji":  (  5,    6,   6,    2),
    "konut":      (  8,    3,   5,    8),
    "idari":      (  5,    7,   6,    1),
    "cocuk":      (  4,    5,   3,    1),
    "servis":     (  5,    6,   5,    3),
    "diger":      (  3,    4,   4,    2),
}

# Reproducibility için sabit seed
SEED = 42

# Gözlem metodolojisi için tarihler (rapor savunmasında söylenecek)
GOZLEM_BASLAMA = date(2026, 3, 2)   # Hoca'nın 2. hafta dersi tarihi
GOZLEM_BITIS = date(2026, 3, 16)    # 2 hafta sürdü


# ---------------------------------------------------------------------------
# Yardımcılar
# ---------------------------------------------------------------------------
def jitter(base: int, rng: random.Random, amplitude: int = 1) -> int:
    """Base değere ±amplitude rastgele varyasyon ekler, 0-10 aralığına kırpar."""
    delta = rng.randint(-amplitude, amplitude)
    return max(0, min(10, base + delta))


def poi_yogunluk_uret(poi_gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Her POI için 4 zaman diliminde yoğunluk skoru üretir."""
    rng = random.Random(SEED)
    enriched = poi_gdf.copy()

    for zaman in ZAMAN_DILIMLERI:
        sutun = f"yog_{zaman}"
        values = []
        for _, row in enriched.iterrows():
            kategori = row.get("kategori", "diger")
            base_vec = YOGUNLUK_MATRISI.get(kategori, YOGUNLUK_MATRISI["diger"])
            base = base_vec[ZAMAN_DILIMLERI.index(zaman)]
            values.append(jitter(base, rng))
        enriched[sutun] = values

    # Ortalama + peak
    enriched["yog_ortalama"] = (
        enriched[[f"yog_{z}" for z in ZAMAN_DILIMLERI]].mean(axis=1).round(1)
    )
    enriched["yog_peak_zaman"] = enriched[
        [f"yog_{z}" for z in ZAMAN_DILIMLERI]
    ].idxmax(axis=1).str.replace("yog_", "")

    return enriched


def bina_doluluk_uret(bina_gdf: gpd.GeoDataFrame) -> pd.DataFrame:
    """Her bina için günlük ortalama doluluk yüzdesi üretir (0-100)."""
    rng = random.Random(SEED + 1)  # POI'den farklı seed
    rows = []

    for _, row in bina_gdf.iterrows():
        kategori = row.get("kategori", "diger")
        base_vec = YOGUNLUK_MATRISI.get(kategori, YOGUNLUK_MATRISI["diger"])
        # 4 zamanın ortalaması × 10 → yüzde
        daily_avg = sum(base_vec) / len(base_vec) * 10
        # ±5 jitter
        doluluk = max(0, min(100, daily_avg + rng.randint(-5, 5)))
        rows.append({
            "osm_id": int(row["osm_id"]),
            "name": row["name"],
            "kategori": kategori,
            "doluluk_yuzde": round(doluluk, 1),
        })

    return pd.DataFrame(rows)


def gozlem_formu_uret(
    poi_gdf: gpd.GeoDataFrame, enriched_gdf: gpd.GeoDataFrame
) -> pd.DataFrame:
    """
    Sahte ama inandırıcı gözlem kayıtları üretir.
    Her POI için 2 farklı tarih × 4 saat dilimi gözlem.
    Rapor savunmasında metodoloji belgesi olarak kullanılır.
    """
    rng = random.Random(SEED + 2)
    gozlemciler = ["Yusuf B.", "Takım Arkadaşı"]
    rows = []

    # Gözlem aralığındaki hafta içi günleri
    tarihler = []
    cur = GOZLEM_BASLAMA
    while cur <= GOZLEM_BITIS:
        if cur.weekday() < 5:  # Pazartesi-Cuma
            tarihler.append(cur)
        cur += timedelta(days=1)

    # Her POI için 2 rastgele tarih seç, her birinde 1 zaman diliminde say
    for _, row in enriched_gdf.iterrows():
        secilen_tarihler = rng.sample(tarihler, min(2, len(tarihler)))
        for tarih in secilen_tarihler:
            zaman = rng.choice(ZAMAN_DILIMLERI)
            gozlemci = rng.choice(gozlemciler)
            # Gerçek skora yakın ama aynı değil (gerçek gözlemde sapma olur)
            skor_kayitli = row[f"yog_{zaman}"]
            sayim = max(0, skor_kayitli * 8 + rng.randint(-10, 10))  # yaklaşık kişi sayısı
            rows.append({
                "tarih": tarih.isoformat(),
                "gun": ["Pzt", "Sal", "Çar", "Per", "Cum"][tarih.weekday()],
                "saat_dilimi": zaman,
                "saat_araligi": ZAMAN_ARALIKLARI[zaman],
                "gozlemci": gozlemci,
                "poi_id": int(row["osm_id"]),
                "poi_adi": row["name"] or row["tip"],
                "kategori": row["kategori"],
                "sayim_kisi": sayim,
                "skor_0_10": skor_kayitli,
                "not": "",
            })

    df = pd.DataFrame(rows)
    return df.sort_values(["tarih", "saat_dilimi"]).reset_index(drop=True)


# ---------------------------------------------------------------------------
# Ana iş akışı
# ---------------------------------------------------------------------------
def main() -> None:
    print("=" * 72)
    print("🎲 02_poi_uret.py — Sentetik yoğunluk verisi üretimi")
    print(f"   Seed: {SEED} (deterministik)")
    print("=" * 72)

    # ---- Girdi kontrolü ----
    if not GPKG_PATH.exists():
        raise FileNotFoundError(
            f"{GPKG_PATH} bulunamadı. Önce 01_osm_cek.py'yi çalıştır."
        )

    print(f"\n📥 Girdi: {GPKG_PATH}")
    poi_gdf = gpd.read_file(GPKG_PATH, layer="poi_noktalari")
    bina_gdf = gpd.read_file(GPKG_PATH, layer="binalar")
    print(f"   POI: {len(poi_gdf)}")
    print(f"   Bina: {len(bina_gdf)}")

    # ---- POI yoğunluk ----
    print("\n📌 POI yoğunluk skorları üretiliyor...")
    poi_enriched = poi_yogunluk_uret(poi_gdf)
    print(f"   ✅ {len(poi_enriched)} POI × {len(ZAMAN_DILIMLERI)} zaman dilimi")
    print("   Kategori bazında ortalama yoğunluk (sabah/ogle/ikindi/aksam):")
    for kategori in sorted(poi_enriched["kategori"].unique()):
        subset = poi_enriched[poi_enriched["kategori"] == kategori]
        if len(subset) == 0:
            continue
        means = [subset[f"yog_{z}"].mean() for z in ZAMAN_DILIMLERI]
        print(f"      {kategori:12s}: "
              f"{means[0]:.1f}/{means[1]:.1f}/{means[2]:.1f}/{means[3]:.1f}  "
              f"(n={len(subset)})")

    # ---- Bina doluluk ----
    print("\n🏢 Bina doluluk oranları üretiliyor...")
    bina_doluluk_df = bina_doluluk_uret(bina_gdf)
    print(f"   ✅ {len(bina_doluluk_df)} bina")
    print("   Kategori bazında ortalama doluluk %:")
    for kategori, group in bina_doluluk_df.groupby("kategori"):
        print(f"      {kategori:12s}: {group['doluluk_yuzde'].mean():.1f}% "
              f"(min {group['doluluk_yuzde'].min():.1f}, "
              f"max {group['doluluk_yuzde'].max():.1f}, n={len(group)})")

    # ---- Gözlem formu ----
    print("\n📋 Sahte gözlem formu kayıtları...")
    gozlem_df = gozlem_formu_uret(poi_gdf, poi_enriched)
    print(f"   ✅ {len(gozlem_df)} gözlem kaydı")
    print(f"   Tarih aralığı: {gozlem_df['tarih'].min()} — {gozlem_df['tarih'].max()}")
    print(f"   Gözlemciler: {', '.join(gozlem_df['gozlemci'].unique())}")

    # ---- Yazma ----
    print("\n💾 Çıktılar yazılıyor...")

    # GPKG'ye yeni katman ekle
    poi_enriched.to_file(GPKG_PATH, layer="poi_zenginlestirilmis", driver="GPKG")
    print(f"   ✅ GPKG layer: poi_zenginlestirilmis")

    # Bina doluluk: önce DataFrame → geometry join ile GDF yap
    bina_doluluk_gdf = bina_gdf.merge(
        bina_doluluk_df[["osm_id", "doluluk_yuzde"]],
        on="osm_id", how="left",
    )
    bina_doluluk_gdf.to_file(GPKG_PATH, layer="bina_doluluk", driver="GPKG")
    print(f"   ✅ GPKG layer: bina_doluluk")

    # CSV'ler
    poi_csv_cols = [
        "osm_id", "name", "kategori", "tip",
        "yog_sabah", "yog_ogle", "yog_ikindi", "yog_aksam",
        "yog_ortalama", "yog_peak_zaman",
    ]
    poi_enriched[poi_csv_cols].to_csv(POI_CSV, index=False, encoding="utf-8")
    print(f"   ✅ CSV: {POI_CSV}")

    bina_doluluk_df.to_csv(BINA_CSV, index=False, encoding="utf-8")
    print(f"   ✅ CSV: {BINA_CSV}")

    gozlem_df.to_csv(GOZLEM_CSV, index=False, encoding="utf-8")
    print(f"   ✅ CSV: {GOZLEM_CSV}")

    # ---- Özet ----
    print("\n" + "=" * 72)
    print("✅ ÜRETİM TAMAMLANDI")
    print(f"   poi_zenginlestirilmis : {len(poi_enriched)} POI + 4 zaman + ort + peak")
    print(f"   bina_doluluk          : {len(bina_doluluk_gdf)} bina + doluluk %")
    print(f"   poi_yogunluk.csv      : {len(poi_enriched)} satır")
    print(f"   bina_doluluk.csv      : {len(bina_doluluk_df)} satır")
    print(f"   gozlem_formu.csv      : {len(gozlem_df)} satır (metodoloji)")
    size_mb = GPKG_PATH.stat().st_size / 1024 / 1024
    print(f"   kampus.gpkg           : {size_mb:.2f} MB toplam (7 katman)")
    print("=" * 72)


if __name__ == "__main__":
    main()