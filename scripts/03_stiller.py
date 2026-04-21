"""
03_stiller.py — Her katman için QML stil dosyası üretir.

Arkadaşın QGIS'te her katmana sağ tık → Properties → Symbology →
Style (alt sol) → Load Style → bu .qml'leri seçecek.

Çıktılar:
    output/stiller/
        kampus_sinir.qml
        binalar.qml
        poi_noktalari.qml
        poi_zenginlestirilmis.qml
        bina_doluluk.qml
        yollar.qml
        yaya_ag.qml

QGIS 3.x uyumlu (testi 3.34 LTR ve 3.44 hedefli).

Çalıştırma:
    conda activate cbs
    python scripts/03_stiller.py
"""
from __future__ import annotations

from pathlib import Path

OUTPUT_DIR = Path("output/stiller")

# ---------------------------------------------------------------------------
# RENK PALETİ (Tematik + Desaturate, profesyonel akademik)
# ---------------------------------------------------------------------------
KATEGORI_RENK = {
    "akademik":  "#1f4e79",
    "saglik":    "#c0392b",
    "sosyal":    "#e67e22",
    "kultur":    "#8e44ad",
    "spor":      "#27ae60",
    "idari":     "#34495e",
    "konut":     "#8b6f47",
    "ulasim":    "#16a085",
    "teknoloji": "#6c5ce7",
    "ticaret":   "#f39c12",
    "cocuk":     "#e84393",
    "servis":    "#95a5a6",
    "diger":     "#7f8c8d",
}

# Kategori başharfleri (POI label için)
KATEGORI_HARF = {
    "akademik":  "A",
    "saglik":    "H",  # Hastane/Health
    "sosyal":    "S",
    "kultur":    "K",
    "spor":      "P",  # sPor (S sosyal ile çakışmasın)
    "idari":     "İ",
    "konut":     "Y",  # Yurt
    "ulasim":    "U",
    "teknoloji": "T",
    "ticaret":   "$",
    "cocuk":     "Ç",
    "servis":    "•",
    "diger":     "?",
}


# ---------------------------------------------------------------------------
# Hex → RGBA string (QGIS simgesi için)
# ---------------------------------------------------------------------------
def hex_to_rgba(hex_color: str, alpha: int = 255) -> str:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"{r},{g},{b},{alpha}"


# ---------------------------------------------------------------------------
# Kampüs sınırı — sarımsı dolu, turuncu kesikli kenar
# ---------------------------------------------------------------------------
def qml_kampus_sinir() -> str:
    return """<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>
<qgis version="3.34" styleCategories="Symbology|Labeling">
  <renderer-v2 type="singleSymbol">
    <symbols>
      <symbol type="fill" name="0">
        <layer class="SimpleFill">
          <Option type="Map">
            <Option type="QString" name="color" value="255,236,179,60"/>
            <Option type="QString" name="outline_color" value="230,126,34,255"/>
            <Option type="QString" name="outline_style" value="dash"/>
            <Option type="QString" name="outline_width" value="0.8"/>
            <Option type="QString" name="outline_width_unit" value="MM"/>
            <Option type="QString" name="style" value="solid"/>
          </Option>
        </layer>
      </symbol>
    </symbols>
  </renderer-v2>
  <labeling type="simple">
    <settings>
      <text-style fontFamily="Arial" fontSize="14" fontWeight="75"
                  textColor="230,126,34,255" fieldName="name"/>
      <text-buffer bufferSize="1" bufferColor="255,255,255,220" bufferDraw="1"/>
      <placement placement="0"/>
    </settings>
  </labeling>
  <layerGeometryType>2</layerGeometryType>
</qgis>
"""


# ---------------------------------------------------------------------------
# Categorized renderer şablonu (binalar & POI için ortak mimari)
# ---------------------------------------------------------------------------
def _kategori_simboller_fill(kategoriler: list[str]) -> str:
    """Polygon fill (bina) sembol listesi."""
    lines = []
    for idx, k in enumerate(kategoriler):
        color = hex_to_rgba(KATEGORI_RENK.get(k, KATEGORI_RENK["diger"]), 200)
        outline = hex_to_rgba(KATEGORI_RENK.get(k, KATEGORI_RENK["diger"]), 255)
        lines.append(f'''      <symbol type="fill" name="{idx}">
        <layer class="SimpleFill">
          <Option type="Map">
            <Option type="QString" name="color" value="{color}"/>
            <Option type="QString" name="outline_color" value="{outline}"/>
            <Option type="QString" name="outline_width" value="0.26"/>
            <Option type="QString" name="outline_width_unit" value="MM"/>
            <Option type="QString" name="style" value="solid"/>
          </Option>
        </layer>
      </symbol>''')
    return "\n".join(lines)


def _kategori_simboller_marker(kategoriler: list[str]) -> str:
    """Point marker (POI) sembol listesi — renkli daire + başharf."""
    lines = []
    for idx, k in enumerate(kategoriler):
        color = hex_to_rgba(KATEGORI_RENK.get(k, KATEGORI_RENK["diger"]), 230)
        outline = hex_to_rgba("#ffffff", 255)
        lines.append(f'''      <symbol type="marker" name="{idx}">
        <layer class="SimpleMarker">
          <Option type="Map">
            <Option type="QString" name="color" value="{color}"/>
            <Option type="QString" name="outline_color" value="{outline}"/>
            <Option type="QString" name="outline_width" value="0.5"/>
            <Option type="QString" name="outline_width_unit" value="MM"/>
            <Option type="QString" name="name" value="circle"/>
            <Option type="QString" name="size" value="4"/>
            <Option type="QString" name="size_unit" value="MM"/>
          </Option>
        </layer>
      </symbol>''')
    return "\n".join(lines)


def _kategori_kategoriler_xml(kategoriler: list[str]) -> str:
    """<categories> bloğu."""
    lines = []
    for idx, k in enumerate(kategoriler):
        lines.append(
            f'      <category render="true" symbol="{idx}" '
            f'value="{k}" label="{k.capitalize()}"/>'
        )
    return "\n".join(lines)


def qml_binalar() -> str:
    kategoriler = list(KATEGORI_RENK.keys())
    return f"""<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>
<qgis version="3.34" styleCategories="Symbology|Labeling">
  <renderer-v2 type="categorizedSymbol" attr="kategori">
    <categories>
{_kategori_kategoriler_xml(kategoriler)}
    </categories>
    <symbols>
{_kategori_simboller_fill(kategoriler)}
    </symbols>
  </renderer-v2>
  <labeling type="simple">
    <settings>
      <text-style fontFamily="Arial" fontSize="8" fontWeight="50"
                  textColor="30,30,30,255" fieldName="name"/>
      <text-buffer bufferSize="0.8" bufferColor="255,255,255,200" bufferDraw="1"/>
      <placement placement="1"/>
    </settings>
  </labeling>
  <layerGeometryType>2</layerGeometryType>
</qgis>
"""


def qml_poi() -> str:
    kategoriler = list(KATEGORI_RENK.keys())
    return f"""<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>
<qgis version="3.34" styleCategories="Symbology|Labeling">
  <renderer-v2 type="categorizedSymbol" attr="kategori">
    <categories>
{_kategori_kategoriler_xml(kategoriler)}
    </categories>
    <symbols>
{_kategori_simboller_marker(kategoriler)}
    </symbols>
  </renderer-v2>
  <labeling type="simple">
    <settings>
      <text-style fontFamily="Arial" fontSize="7" fontWeight="50"
                  textColor="30,30,30,255" fieldName="name"/>
      <text-buffer bufferSize="0.6" bufferColor="255,255,255,200" bufferDraw="1"/>
      <placement placement="2"/>
    </settings>
  </labeling>
  <layerGeometryType>0</layerGeometryType>
</qgis>
"""


# ---------------------------------------------------------------------------
# Yollar — highway_type'a göre kategorize
# ---------------------------------------------------------------------------
YOL_STIL = {
    # (width_mm, color_rgba)
    "primary":         (1.6, "241,196,15,255"),
    "primary_link":    (1.2, "241,196,15,200"),
    "secondary":       (1.2, "241,166,15,255"),
    "secondary_link":  (0.9, "241,166,15,200"),
    "tertiary":        (0.9, "255,200,60,255"),
    "tertiary_link":   (0.7, "255,200,60,200"),
    "residential":     (0.6, "220,220,220,255"),
    "service":         (0.4, "200,200,200,255"),
    "living_street":   (0.5, "200,220,240,255"),
    "pedestrian":      (0.5, "180,220,180,255"),
    "footway":         (0.3, "150,200,150,200"),
    "path":            (0.3, "150,180,150,180"),
    "steps":           (0.3, "120,160,120,255"),
    "track":           (0.3, "170,140,110,200"),
    "unclassified":    (0.5, "180,180,180,255"),
    "trunk":           (1.8, "200,130,50,255"),
    "trunk_link":      (1.3, "200,130,50,200"),
}


def qml_yollar() -> str:
    cats = list(YOL_STIL.keys())
    symbols = []
    categories_xml = []

    for idx, t in enumerate(cats):
        width, color = YOL_STIL[t]
        symbols.append(f'''      <symbol type="line" name="{idx}">
        <layer class="SimpleLine">
          <Option type="Map">
            <Option type="QString" name="line_color" value="{color}"/>
            <Option type="QString" name="line_width" value="{width}"/>
            <Option type="QString" name="line_width_unit" value="MM"/>
            <Option type="QString" name="line_style" value="solid"/>
            <Option type="QString" name="capstyle" value="round"/>
            <Option type="QString" name="joinstyle" value="round"/>
          </Option>
        </layer>
      </symbol>''')
        categories_xml.append(
            f'      <category render="true" symbol="{idx}" '
            f'value="{t}" label="{t}"/>'
        )

    return f"""<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>
<qgis version="3.34" styleCategories="Symbology">
  <renderer-v2 type="categorizedSymbol" attr="highway_type">
    <categories>
{chr(10).join(categories_xml)}
    </categories>
    <symbols>
{chr(10).join(symbols)}
    </symbols>
  </renderer-v2>
  <layerGeometryType>1</layerGeometryType>
</qgis>
"""


# ---------------------------------------------------------------------------
# Yaya ağı — tek tip yeşil çizgi
# ---------------------------------------------------------------------------
def qml_yaya_ag() -> str:
    return """<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>
<qgis version="3.34" styleCategories="Symbology">
  <renderer-v2 type="singleSymbol">
    <symbols>
      <symbol type="line" name="0">
        <layer class="SimpleLine">
          <Option type="Map">
            <Option type="QString" name="line_color" value="39,174,96,220"/>
            <Option type="QString" name="line_width" value="0.6"/>
            <Option type="QString" name="line_width_unit" value="MM"/>
            <Option type="QString" name="line_style" value="dash"/>
          </Option>
        </layer>
      </symbol>
    </symbols>
  </renderer-v2>
  <layerGeometryType>1</layerGeometryType>
</qgis>
"""


# ---------------------------------------------------------------------------
# Bina doluluk — Graduated Colors (Hoca Hafta 6 tam karşılığı!)
# ---------------------------------------------------------------------------
def qml_bina_doluluk() -> str:
    # 5 sınıf: Quantile breaks
    ranges = [
        (0,   30,  "39,174,96,210",  "Düşük (0-30%)"),
        (30,  50,  "130,204,96,210", "Orta-Düşük (30-50%)"),
        (50,  65,  "241,196,15,210", "Orta (50-65%)"),
        (65,  80,  "230,126,34,220", "Yoğun (65-80%)"),
        (80,  101, "192,57,43,230",  "Çok Yoğun (80%+)"),
    ]
    symbols = []
    ranges_xml = []

    for idx, (lo, hi, color, label) in enumerate(ranges):
        symbols.append(f'''      <symbol type="fill" name="{idx}">
        <layer class="SimpleFill">
          <Option type="Map">
            <Option type="QString" name="color" value="{color}"/>
            <Option type="QString" name="outline_color" value="50,50,50,255"/>
            <Option type="QString" name="outline_width" value="0.26"/>
            <Option type="QString" name="outline_width_unit" value="MM"/>
            <Option type="QString" name="style" value="solid"/>
          </Option>
        </layer>
      </symbol>''')
        ranges_xml.append(
            f'      <range render="true" symbol="{idx}" '
            f'lower="{lo}" upper="{hi}" label="{label}"/>'
        )

    return f"""<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>
<qgis version="3.34" styleCategories="Symbology|Labeling">
  <renderer-v2 type="graduatedSymbol" attr="doluluk_yuzde" graduatedMethod="GraduatedColor">
    <ranges>
{chr(10).join(ranges_xml)}
    </ranges>
    <symbols>
{chr(10).join(symbols)}
    </symbols>
  </renderer-v2>
  <labeling type="simple">
    <settings>
      <text-style fontFamily="Arial" fontSize="8" fontWeight="75"
                  textColor="20,20,20,255" fieldName="name"/>
      <text-buffer bufferSize="1" bufferColor="255,255,255,220" bufferDraw="1"/>
      <placement placement="1"/>
    </settings>
  </labeling>
  <layerGeometryType>2</layerGeometryType>
</qgis>
"""


# ---------------------------------------------------------------------------
# POI zenginleştirilmiş — aynı kategori renkleri, ama boyut yog_ortalama'ya göre
# ---------------------------------------------------------------------------
def qml_poi_zenginlestirilmis() -> str:
    """Kategori rengi + yog_ortalama değerine göre boyut (data-defined)."""
    kategoriler = list(KATEGORI_RENK.keys())
    symbols = []
    categories_xml = []

    for idx, k in enumerate(kategoriler):
        color = hex_to_rgba(KATEGORI_RENK.get(k, KATEGORI_RENK["diger"]), 230)
        outline = hex_to_rgba("#ffffff", 255)
        # Boyut expression: 2 + yog_ortalama/2 → 2-7 mm aralığı
        symbols.append(f'''      <symbol type="marker" name="{idx}">
        <layer class="SimpleMarker">
          <Option type="Map">
            <Option type="QString" name="color" value="{color}"/>
            <Option type="QString" name="outline_color" value="{outline}"/>
            <Option type="QString" name="outline_width" value="0.5"/>
            <Option type="QString" name="outline_width_unit" value="MM"/>
            <Option type="QString" name="name" value="circle"/>
            <Option type="QString" name="size" value="4"/>
            <Option type="QString" name="size_unit" value="MM"/>
          </Option>
          <data_defined_properties>
            <Option type="Map">
              <Option type="Map" name="size">
                <Option type="bool" name="active" value="true"/>
                <Option type="QString" name="expression" value="2 + &quot;yog_ortalama&quot;/2"/>
                <Option type="int" name="type" value="3"/>
              </Option>
            </Option>
          </data_defined_properties>
        </layer>
      </symbol>''')
        categories_xml.append(
            f'      <category render="true" symbol="{idx}" '
            f'value="{k}" label="{k.capitalize()}"/>'
        )

    return f"""<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>
<qgis version="3.34" styleCategories="Symbology|Labeling">
  <renderer-v2 type="categorizedSymbol" attr="kategori">
    <categories>
{chr(10).join(categories_xml)}
    </categories>
    <symbols>
{chr(10).join(symbols)}
    </symbols>
  </renderer-v2>
  <labeling type="simple">
    <settings>
      <text-style fontFamily="Arial" fontSize="7" fontWeight="50"
                  textColor="30,30,30,255" fieldName="name"/>
      <text-buffer bufferSize="0.6" bufferColor="255,255,255,200" bufferDraw="1"/>
      <placement placement="2"/>
    </settings>
  </labeling>
  <layerGeometryType>0</layerGeometryType>
</qgis>
"""


# ---------------------------------------------------------------------------
# Ana iş akışı
# ---------------------------------------------------------------------------
def main() -> None:
    print("=" * 72)
    print("🎨 03_stiller.py — QML stil dosyaları üretimi")
    print("=" * 72)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    stiller = {
        "kampus_sinir.qml":          qml_kampus_sinir,
        "binalar.qml":               qml_binalar,
        "poi_noktalari.qml":         qml_poi,
        "poi_zenginlestirilmis.qml": qml_poi_zenginlestirilmis,
        "bina_doluluk.qml":          qml_bina_doluluk,
        "yollar.qml":                qml_yollar,
        "yaya_ag.qml":               qml_yaya_ag,
    }

    for name, fn in stiller.items():
        out = OUTPUT_DIR / name
        content = fn()
        out.write_text(content, encoding="utf-8")
        size_kb = out.stat().st_size / 1024
        print(f"   ✅ {name:35s} ({size_kb:.1f} KB)")

    print("\n" + "=" * 72)
    print(f"✅ {len(stiller)} stil dosyası üretildi → {OUTPUT_DIR}/")
    print("=" * 72)
    print()
    print("Arkadaşın QGIS'te kullanacak:")
    print("  1. Her katmana sağ tık → Properties → Symbology")
    print("  2. Alt solda 'Style' → Load Style")
    print("  3. ilgili .qml dosyasını seç → OK")
    print()
    print("Renk paleti:")
    for k, hex_c in KATEGORI_RENK.items():
        print(f"   {k:12s} {hex_c}")


if __name__ == "__main__":
    main()