<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>
<qgis version="3.34" styleCategories="Symbology|Labeling">
  <renderer-v2 type="graduatedSymbol" attr="doluluk_yuzde" graduatedMethod="GraduatedColor">
    <ranges>
      <range render="true" symbol="0" lower="0" upper="30" label="Düşük (0-30%)"/>
      <range render="true" symbol="1" lower="30" upper="50" label="Orta-Düşük (30-50%)"/>
      <range render="true" symbol="2" lower="50" upper="65" label="Orta (50-65%)"/>
      <range render="true" symbol="3" lower="65" upper="80" label="Yoğun (65-80%)"/>
      <range render="true" symbol="4" lower="80" upper="101" label="Çok Yoğun (80%+)"/>
    </ranges>
    <symbols>
      <symbol type="fill" name="0">
        <layer class="SimpleFill">
          <Option type="Map">
            <Option type="QString" name="color" value="39,174,96,210"/>
            <Option type="QString" name="outline_color" value="50,50,50,255"/>
            <Option type="QString" name="outline_width" value="0.26"/>
            <Option type="QString" name="outline_width_unit" value="MM"/>
            <Option type="QString" name="style" value="solid"/>
          </Option>
        </layer>
      </symbol>
      <symbol type="fill" name="1">
        <layer class="SimpleFill">
          <Option type="Map">
            <Option type="QString" name="color" value="130,204,96,210"/>
            <Option type="QString" name="outline_color" value="50,50,50,255"/>
            <Option type="QString" name="outline_width" value="0.26"/>
            <Option type="QString" name="outline_width_unit" value="MM"/>
            <Option type="QString" name="style" value="solid"/>
          </Option>
        </layer>
      </symbol>
      <symbol type="fill" name="2">
        <layer class="SimpleFill">
          <Option type="Map">
            <Option type="QString" name="color" value="241,196,15,210"/>
            <Option type="QString" name="outline_color" value="50,50,50,255"/>
            <Option type="QString" name="outline_width" value="0.26"/>
            <Option type="QString" name="outline_width_unit" value="MM"/>
            <Option type="QString" name="style" value="solid"/>
          </Option>
        </layer>
      </symbol>
      <symbol type="fill" name="3">
        <layer class="SimpleFill">
          <Option type="Map">
            <Option type="QString" name="color" value="230,126,34,220"/>
            <Option type="QString" name="outline_color" value="50,50,50,255"/>
            <Option type="QString" name="outline_width" value="0.26"/>
            <Option type="QString" name="outline_width_unit" value="MM"/>
            <Option type="QString" name="style" value="solid"/>
          </Option>
        </layer>
      </symbol>
      <symbol type="fill" name="4">
        <layer class="SimpleFill">
          <Option type="Map">
            <Option type="QString" name="color" value="192,57,43,230"/>
            <Option type="QString" name="outline_color" value="50,50,50,255"/>
            <Option type="QString" name="outline_width" value="0.26"/>
            <Option type="QString" name="outline_width_unit" value="MM"/>
            <Option type="QString" name="style" value="solid"/>
          </Option>
        </layer>
      </symbol>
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
