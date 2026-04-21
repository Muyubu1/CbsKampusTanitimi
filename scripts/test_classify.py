"""classify_building için sanity check."""
import sys
import importlib.util

spec = importlib.util.spec_from_file_location("osm_cek", "scripts/01_osm_cek.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
classify = mod.classify_building

cases = [
    ({"name": "DÜBİT", "building": "yes"}, "teknoloji"),
    ({"name": "Halkbank", "building": "yes", "amenity": "bank"}, "ticaret"),
    ({"name": "Ziraat ATM", "building": "yes", "amenity": "atm"}, "ticaret"),
    ({"name": "Orman Fakültesi", "building": "yes"}, "akademik"),
    ({"name": "Ormancılık MYO", "building": "yes"}, "akademik"),
    ({"name": "Mühendislik Fakültesi B Blok", "building": "yes"}, "akademik"),
    ({"name": "Düzce Üniversitesi Kütüphanesi", "building": "yes"}, "kultur"),
    ({"name": "Düzce Üniversitesi Hastanesi", "building": "hospital"}, "saglik"),
    ({"name": "Hastane Acil Girişi", "building": "yes"}, "saglik"),
    ({"name": "Mahpeyker Sultan Kız Yurdu", "building": "dormitory"}, "konut"),
    ({"name": "Orhangazi Merkez Cami", "building": "mosque"}, "kultur"),
    ({"name": "İlahiyat Uygulama Cami", "building": "yes"}, "kultur"),
    ({"name": "Yüzme Havuzu", "building": "yes"}, "spor"),
    ({"name": "Düzce Üniversitesi Stadyumu", "building": "yes"}, "spor"),
    ({"name": "", "building": "industrial"}, "teknoloji"),
    ({"name": "Rektörlük Binası", "building": "yes"}, "idari"),
    ({"name": "Teknopark Ofis", "building": "yes"}, "teknoloji"),
    ({"name": "Araştırma Merkezi", "building": "yes"}, "teknoloji"),
    ({"name": "", "building": "yes"}, "diger"),
    ({"name": "Beçi Minibüsçüler Koop.", "building": "yes"}, "ulasim"),
    ({"name": "Tarım Kredi Kooperatifi", "building": "yes"}, "ticaret"),
]

fails = 0
for tags, expected in cases:
    got = classify(tags)
    ok = "PASS" if got == expected else "FAIL"
    if got != expected:
        fails += 1
    print(f"  [{ok}] {str(tags):75s} -> got: {got:10s} expected: {expected}")

print()
if fails:
    print(f"{fails}/{len(cases)} test başarısız!")
    sys.exit(1)
else:
    print(f"Hepsi geçti ({len(cases)} test).")
