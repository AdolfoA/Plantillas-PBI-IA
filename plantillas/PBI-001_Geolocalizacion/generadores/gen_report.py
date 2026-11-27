import json, os, hashlib, shutil
AQUI = os.path.dirname(os.path.abspath(__file__))
PLANTILLA = os.path.dirname(AQUI)
from PIL import Image, ImageDraw, ImageFont

NAME = "Ventas_Cobranzas_VE"
RP = os.path.join(PLANTILLA, "pbip", NAME, f"{NAME}.Report")
shutil.rmtree(os.path.join(RP, "definition", "pages"), ignore_errors=True)
S = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/"
VC = S + "visualContainer/2.7.0/schema.json"
IDX = json.load(open(os.path.join(AQUI, "model_index.json"), encoding="utf-8"))
MEAS = "_Medidas"

NAVY, NAVY2, TEAL, GOLD, ORANGE, RED, SKY, GREEN = "#14365D", "#1F4E79", "#2A9D8F", "#E9C46A", "#F4A261", "#E76F51", "#4BA3C3", "#3A9D5D"
BG, CARD, INK, MUTED, LINE = "#EEF2F7", "#FFFFFF", "#1B2A41", "#5B6B7F", "#DCE3EC"

def wjson(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
def hid(s): return hashlib.md5(s.encode()).hexdigest()[:20]

# ---------- expresiones PBIR ----------
def lit(v):
    if isinstance(v, bool): return {"expr": {"Literal": {"Value": "true" if v else "false"}}}
    if isinstance(v, (int, float)): return {"expr": {"Literal": {"Value": f"{v}D"}}}
    return {"expr": {"Literal": {"Value": "'" + str(v).replace("'", "''") + "'"}}}
def color(c): return {"solid": {"color": lit(c)}}
def obj(**props): return [{"properties": props}]

USED = []
def M(name):
    assert name in IDX["measures"], name; USED.append(("M", name))
    return ("M", MEAS, name)
def C(table, col):
    assert col in IDX["cols"][table], (table, col); USED.append(("C", table, col))
    return ("C", table, col)
def field(f):
    kind, t, p = f
    return {("Measure" if kind == "M" else "Column"): {"Expression": {"SourceRef": {"Entity": t}}, "Property": p}}
def proj(f, display=None):
    d = {"field": field(f), "queryRef": f"{f[1]}.{f[2]}", "nativeQueryRef": f[2]}
    if display: d["displayName"] = display
    return d

# ---------- contenedores ----------
def container(title=None, bg=CARD, border=True, shadow=True, title_size=12):
    o = {"background": obj(show=lit(True), color=color(bg), transparency=lit(0)),
         "border": obj(show=lit(border), color=color(LINE), radius=lit(10)),
         "dropShadow": obj(show=lit(shadow), preset=lit("BottomRight"), position=lit("Outer"), transparency=lit(85)),
         "padding": obj(top=lit(6), bottom=lit(6), left=lit(10), right=lit(10))}
    if title:
        o["title"] = obj(show=lit(True), text=lit(title), fontColor=color(INK), fontSize=lit(title_size),
                         fontFamily=lit("Segoe UI Semibold"), alignment=lit("left"))
    else:
        o["title"] = obj(show=lit(False))
    return o

class Page:
    def __init__(self, key, display, subtitle):
        self.name = hid("page-" + key); self.display = display; self.subtitle = subtitle
        self.visuals = []; self.z = 0
    def add(self, vname, x, y, w, h, visual, vco=None, key=None):
        self.z += 1000
        v = {"$schema": VC, "name": hid(self.name + (key or vname)),
             "position": {"x": x, "y": y, "z": self.z, "width": w, "height": h, "tabOrder": self.z},
             "visual": visual}
        if vco: v["visual"]["visualContainerObjects"] = vco
        self.visuals.append(v)

def query(roles, sort=None):
    qs = {r: {"projections": [proj(f) if not isinstance(f, tuple) or len(f) == 3 else proj(f[0], f[1]) for f in fs]}
          for r, fs in roles.items()}
    q = {"queryState": qs}
    if sort:
        f, d = sort
        q["sortDefinition"] = {"sort": [{"field": field(f), "direction": d}], "isDefaultSort": True}
    return q

# ---------- tipos de visual ----------
def textbox(runs_lines, align="left"):
    paras = []
    for runs in runs_lines:
        paras.append({"textRuns": [{"value": t, "textStyle": st} for t, st in runs],
                      "horizontalTextAlignment": align})
    return {"visualType": "textbox", "objects": {"general": obj(paragraphs=paras) if False else
            [{"properties": {"paragraphs": paras}}]}, "drillFilterOtherVisuals": True}

def kpi_cards(measures):
    return {"visualType": "cardVisual", "query": query({"Data": [M(m) for m in measures]}),
            "objects": {
                "value": [{"properties": {"fontSize": lit(20), "fontColor": color(NAVY2), "fontFamily": lit("Segoe UI Semibold")}, "selector": {"id": "default"}}],
                "label": [{"properties": {"fontSize": lit(10), "fontColor": color(MUTED)}, "selector": {"id": "default"}}],
                "accentBar": [{"properties": {"show": lit(True), "color": color(TEAL)}, "selector": {"id": "default"}}],
                "padding": [{"properties": {"paddingUniform": lit(4)}, "selector": {"id": "default"}}]},
            "drillFilterOtherVisuals": True}

def slicer(f, title, search=False):
    return {"visualType": "slicer", "query": query({"Values": [f]}),
            "objects": {"data": obj(mode=lit("Dropdown")),
                        "general": obj(selfFilterEnabled=lit(search)),
                        "header": obj(show=lit(True), text=lit(title), fontColor=color(MUTED), textSize=lit(9)),
                        "items": obj(fontColor=color(INK), textSize=lit(10))},
            "drillFilterOtherVisuals": True}

def labels_on(extra=None):
    d = {"labels": obj(show=lit(True), color=color(INK), fontSize=lit(9), labelDisplayUnits=lit(1000))}
    if extra: d.update(extra)
    return d

def bar(vt, cat, vals, series=None, sort=None, fill=None, labels=True):
    roles = {"Category": [cat], "Y": vals}
    if series: roles["Series"] = [series]
    objs = labels_on() if labels else {}
    if fill: objs["dataPoint"] = obj(fill=color(fill))
    objs["valueAxis"] = obj(show=lit(False)) if vt in ("clusteredBarChart",) else obj(gridlineColor=color(LINE))
    return {"visualType": vt, "query": query(roles, sort), "objects": objs, "drillFilterOtherVisuals": True}

def combo(cat, cols, lines, sort):
    return {"visualType": "lineClusteredColumnComboChart",
            "query": query({"Category": [cat], "Y": cols, "Y2": lines}, sort),
            "objects": {"dataPoint": [{"properties": {"fill": color(NAVY2)}, "selector": {"metadata": f"{MEAS}.{cols[0][2]}"}},
                                      {"properties": {"fill": color(ORANGE)}, "selector": {"metadata": f"{MEAS}.{lines[0][2]}"}}],
                        "lineStyles": obj(strokeWidth=lit(3), showMarker=lit(True)),
                        "legend": obj(show=lit(True), position=lit("Top")),
                        "valueAxis": obj(gridlineColor=color(LINE))},
            "drillFilterOtherVisuals": True}

def donut(cat, val):
    return {"visualType": "donutChart", "query": query({"Category": [cat], "Y": [val]}),
            "objects": {"legend": obj(show=lit(True), position=lit("Right")),
                        "labels": obj(show=lit(True), labelStyle=lit("Percent of total"), fontSize=lit(9)),
                        "slices": obj(innerRadiusRatio=lit(62))},
            "drillFilterOtherVisuals": True}

def azmap(lat, lon, size, series=None, tooltips=(), heat=False, bubble_color=None):
    roles = {"Y": [lat], "X": [lon], "Size": [size]}
    if series: roles["Series"] = [series]
    if tooltips: roles["Tooltips"] = list(tooltips)
    objs = {"bubbleLayer": obj(show=lit(not heat), sizeByValue=lit(True), bubbleRadius=lit(3), transparency=lit(25)),
            "legend": obj(show=lit(bool(series)), position=lit("Bottom"))}
    if bubble_color: objs["dataPoint"] = obj(fill=color(bubble_color))
    if heat:
        objs["heatMapLayer"] = obj(show=lit(True), heatMapRadius=lit(18), heatMapUseSize=lit(True),
                                   heatMapIntensity=lit(1), heatMapColorLow=color("#2A9D8F"),
                                   heatMapColorCenter=color("#E9C46A"), heatMapColorHigh=color("#C0392B"))
    return {"visualType": "azureMap", "query": query(roles), "objects": objs, "drillFilterOtherVisuals": True}

def table(cols, sort=None):
    return {"visualType": "tableEx", "query": query({"Values": cols}, sort),
            "objects": {"columnHeaders": obj(backColor=color(NAVY2), fontColor=color("#FFFFFF"), bold=lit(True)),
                        "values": obj(backColorSecondary=color("#F5F8FB"), fontColor=color(INK)),
                        "grid": obj(gridVertical=lit(False), rowPadding=lit(4))},
            "drillFilterOtherVisuals": True}

def matrix(rows, vals):
    return {"visualType": "pivotTable", "query": query({"Rows": rows, "Values": vals}),
            "objects": {"columnHeaders": obj(backColor=color(NAVY2), fontColor=color("#FFFFFF"), bold=lit(True)),
                        "rowHeaders": obj(fontColor=color(INK)),
                        "subTotals": obj(rowSubtotals=lit(True)),
                        "values": obj(backColorSecondary=color("#F5F8FB"))},
            "drillFilterOtherVisuals": True}

def scatter(cat, x, y, series):
    return {"visualType": "scatterChart",
            "query": query({"Category": [cat], "X": [x], "Y": [y], "Series": [series]}),
            "objects": {"legend": obj(show=lit(True), position=lit("Top")),
                        "valueAxis": obj(gridlineColor=color(LINE))},
            "drillFilterOtherVisuals": True}

def image(item):
    return {"visualType": "image",
            "objects": {"general": [{"properties": {"imageUrl": {"expr": {"ResourcePackageItem": {
                "PackageName": "RegisteredResources", "PackageType": 1, "ItemName": item}}}}}],
                        "imageScaling": obj(imageScalingType=lit("Fit"))},
            "drillFilterOtherVisuals": True}

# ---------- cabecera común ----------
def header(p):
    p.add("banda", 0, 0, 1280, 68, textbox([[(" ", {"fontSize": "8pt"})]]),
          container(bg=NAVY, border=False, shadow=False), key="banda")
    p.add("logo", 14, 8, 52, 52, image(LOGO), container(bg=NAVY, border=False, shadow=False), key="logo")
    W = {"color": "#FFFFFF"}
    p.add("titulo", 72, 2, 640, 64, textbox([
        [("DISTRIBUIDORA DEMO VE  ·  ", {"fontFamily": "Segoe UI", "fontSize": "10pt", "color": "#9FC3E7"}),
         (p.subtitle.upper(), {"fontFamily": "Segoe UI Semibold", "fontSize": "10pt", "color": "#E9C46A"})],
        [("Ventas y Cobranzas · Venezuela", {"fontFamily": "Segoe UI Semibold", "fontSize": "17pt", **W})]]),
        container(bg=NAVY, border=False, shadow=False), key="titulo")
    p.add("corte", 900, 18, 366, 36, textbox([[("Datos al 26/11/2026  ·  Cifras en USD",
          {"fontFamily": "Segoe UI", "fontSize": "10pt", "color": "#C9D8EA"})]], align="right"),
          container(bg=NAVY, border=False, shadow=False), key="corte")
    # segmentadores
    sl = [(C("DimCalendario", "Año"), "Año"), (C("DimCalendario", "Mes"), "Mes"),
          (C("DimEstado", "Region"), "Región"), (C("DimEstado", "Estado"), "Estado"),
          (C("DimMunicipio", "MunicipioEstado"), "Municipio"), (C("DimCliente", "Segmento"), "Segmento")]
    for i, (f, t) in enumerate(sl):
        p.add(f"sl{i}", 16 + i * 209, 74, 201, 62, slicer(f, t, search=(t == "Municipio")), container(), key=f"sl{i}")

LOGO = "logo_distribuidora_demo.png"
pages = []

# ===== Página 1: Resumen ejecutivo =====
p = Page("resumen", "Resumen ejecutivo", "Resumen ejecutivo"); header(p)
p.add("kpis", 16, 142, 1248, 112, kpi_cards(["Ventas Netas", "Crecimiento Ventas %", "Margen %", "Cobranza",
                                             "% Efectividad Cobranza", "Saldo por Cobrar"]), container())
p.add("combo", 16, 262, 768, 220, combo(C("DimCalendario", "AñoMes"), [M("Ventas Netas")], [M("Cobranza")],
      (C("DimCalendario", "AñoMes"), "Ascending")), container("Ventas vs. cobranza por mes"))
p.add("mapa", 794, 262, 470, 448, azmap(C("DimEstado", "Latitud"), C("DimEstado", "Longitud"), M("Ventas Netas"),
      series=C("DimEstado", "Region"), tooltips=[M("Crecimiento Ventas %"), M("% Efectividad Cobranza"), M("Margen %")]),
      container("Ventas por estado"))
p.add("region", 16, 492, 380, 218, bar("clusteredBarChart", C("DimEstado", "Region"), [M("Ventas Netas")],
      sort=(M("Ventas Netas"), "Descending"), fill=NAVY2), container("Ventas por región"))
p.add("categoria", 406, 492, 378, 218, donut(C("DimProducto", "Categoria"), M("Ventas Netas")),
      container("Mezcla de ventas por categoría"))
pages.append(p)

# ===== Página 2: Ventas geográficas =====
p = Page("geo", "Ventas geográficas", "Ventas geográficas"); header(p)
p.add("kpis", 16, 142, 1248, 112, kpi_cards(["Ventas Netas", "Ventas Año Anterior", "Crecimiento Ventas %",
                                             "Clientes Activos", "Ticket Promedio", "Unidades Vendidas"]), container())
p.add("mapa", 16, 262, 760, 448, azmap(C("DimMunicipio", "Latitud"), C("DimMunicipio", "Longitud"), M("Ventas Netas"),
      series=C("DimEstado", "Region"),
      tooltips=[M("Tooltip Ubicación"), M("Ventas Netas"), M("Crecimiento Ventas %"), M("Margen %"), M("Clientes Activos")]),
      container("Ventas por municipio (tamaño = ventas, color = región)"))
p.add("top10", 786, 262, 478, 218, bar("clusteredBarChart", C("DimMunicipio", "MunicipioEstado"), [M("Ventas Top 10 Municipios")],
      sort=(M("Ventas Top 10 Municipios"), "Descending"), fill=TEAL), container("Top 10 municipios"))
p.add("matriz", 786, 490, 478, 220, matrix([C("DimEstado", "Region"), C("DimEstado", "Estado"), C("DimMunicipio", "Municipio")],
      [M("Ventas Netas"), M("Crecimiento Ventas %"), M("Margen %")]), container("Detalle Región › Estado › Municipio"))
pages.append(p)

# ===== Página 3: Cobranzas y cartera =====
p = Page("cobranza", "Cobranzas y cartera", "Cobranzas y cartera"); header(p)
p.add("kpis", 16, 142, 1248, 112, kpi_cards(["Cobranza", "% Efectividad Cobranza", "Cartera Vencida",
                                             "% Cartera Vencida", "Cartera > 90 días", "DSO (días)"]), container())
p.add("mapa", 16, 262, 620, 448, azmap(C("DimCliente", "Latitud"), C("DimCliente", "Longitud"), M("Cartera Vencida"),
      tooltips=[M("Cartera Vencida"), M("% Cartera Vencida"), M("Días Promedio de Cobro")], heat=True),
      container("Mapa de calor de la cartera vencida"))
p.add("aging", 646, 262, 618, 218, bar("clusteredColumnChart", C("FactFacturas", "RangoAntiguedad"), [M("Saldo por Cobrar")],
      sort=(C("FactFacturas", "RangoAntiguedad"), "Ascending"), fill=RED), container("Antigüedad de la cartera"))
p.add("formas", 646, 490, 618, 220, bar("columnChart", C("DimCalendario", "AñoMes"), [M("Cobranza")],
      series=C("FactCobranzas", "FormaPago"), sort=(C("DimCalendario", "AñoMes"), "Ascending"), labels=False),
      container("Cobranza mensual por forma de pago"))
pages.append(p)

# ===== Página 4: Clientes y vendedores =====
p = Page("clientes", "Clientes y vendedores", "Clientes y vendedores"); header(p)
p.add("mapa", 16, 140, 520, 300, azmap(C("DimCliente", "Latitud"), C("DimCliente", "Longitud"), M("Ventas Netas"),
      series=C("DimCliente", "Segmento"), tooltips=[M("Ventas Netas"), M("Saldo por Cobrar")]),
      container("Ubicación de clientes por segmento"))
p.add("vend", 546, 140, 718, 300, table([C("DimVendedor", "Vendedor"), C("DimVendedor", "Region"), M("Ventas Netas"),
      M("Meta Ventas"), M("Cumplimiento Meta %"), M("Cobranza"), M("Cartera Vencida")],
      sort=(M("Ventas Netas"), "Descending")), container("Desempeño de vendedores"))
p.add("deud", 16, 450, 800, 260, table([C("DimCliente", "Cliente"), C("DimCliente", "Estado"), C("DimCliente", "Municipio"),
      C("DimCliente", "Segmento"), M("Saldo por Cobrar"), M("Cartera > 90 días"), M("Días Promedio de Cobro")],
      sort=(M("Saldo por Cobrar"), "Descending")), container("Principales deudores"))
p.add("disp", 826, 450, 438, 260, scatter(C("DimCliente", "Cliente"), M("Ventas Netas"), M("% Cartera Vencida"),
      C("DimCliente", "Segmento")), container("Ventas vs. % cartera vencida por cliente"))
pages.append(p)

# ---------- escribir ----------
D = f"{RP}/definition"
wjson(f"{D}/version.json", {"$schema": S + "versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
RV = {"visual": "2.7.0", "report": "3.2.0", "page": "2.1.0"}
wjson(f"{D}/report.json", {
    "$schema": S + "report/3.2.0/schema.json",
    "themeCollection": {
        "baseTheme": {"name": "CY26SU02", "reportVersionAtImport": RV, "type": "SharedResources"},
        "customTheme": {"name": "TemaVentasVE.json", "reportVersionAtImport": RV, "type": "RegisteredResources"}},
    "resourcePackages": [
        {"name": "SharedResources", "type": "SharedResources",
         "items": [{"name": "CY26SU02", "path": "BaseThemes/CY26SU02.json", "type": "BaseTheme"}]},
        {"name": "RegisteredResources", "type": "RegisteredResources",
         "items": [{"name": "TemaVentasVE.json", "path": "TemaVentasVE.json", "type": "CustomTheme"},
                   {"name": LOGO, "path": LOGO, "type": "Image"}]}],
    "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": "AllowSummarized",
                 "defaultDrillFilterOtherVisuals": True, "allowChangeFilterTypes": True,
                 "useEnhancedTooltips": True, "useDefaultAggregateDisplayName": True}})
wjson(f"{D}/pages/pages.json", {"$schema": S + "pagesMetadata/1.0.0/schema.json",
                                "pageOrder": [p.name for p in pages], "activePageName": pages[0].name})
for p in pages:
    wjson(f"{D}/pages/{p.name}/page.json", {
        "$schema": S + "page/2.1.0/schema.json", "name": p.name, "displayName": p.display,
        "displayOption": "FitToPage", "height": 720, "width": 1280,
        "objects": {"background": obj(color=color(BG), transparency=lit(0)),
                    "outspace": obj(color=color(BG))}})
    for v in p.visuals:
        wjson(f"{D}/pages/{p.name}/visuals/{v['name']}/visual.json", v)

# ---------- tema ----------
theme = {
    "name": "Tema Ventas VE",
    "dataColors": [NAVY2, TEAL, GOLD, ORANGE, RED, SKY, "#8E7CC3", GREEN, "#6C757D", "#F28FAD", "#264653", "#B5838D"],
    "background": CARD, "foreground": INK, "tableAccent": NAVY2,
    "good": GREEN, "neutral": GOLD, "bad": RED, "maximum": NAVY2, "center": GOLD, "minimum": "#DCEAF7",
    "textClasses": {
        "callout": {"fontSize": 22, "fontFace": "Segoe UI Semibold", "color": NAVY2},
        "title": {"fontSize": 12, "fontFace": "Segoe UI Semibold", "color": INK},
        "header": {"fontSize": 11, "fontFace": "Segoe UI Semibold", "color": INK},
        "label": {"fontSize": 10, "fontFace": "Segoe UI", "color": MUTED}},
    "visualStyles": {
        "*": {"*": {
            "background": [{"show": True, "color": {"solid": {"color": CARD}}, "transparency": 0}],
            "border": [{"show": True, "color": {"solid": {"color": LINE}}, "radius": 10}],
            "dropShadow": [{"show": True, "preset": "BottomRight", "position": "Outer", "transparency": 85}],
            "title": [{"show": True, "fontColor": {"solid": {"color": INK}}, "fontSize": 12, "fontFamily": "Segoe UI Semibold"}]}},
        "page": {"*": {"background": [{"color": {"solid": {"color": BG}}, "transparency": 0}],
                       "outspace": [{"color": {"solid": {"color": BG}}}]}}}}
SR = f"{RP}/StaticResources"
wjson(f"{SR}/RegisteredResources/TemaVentasVE.json", theme)
wjson(f"{SR}/SharedResources/BaseThemes/CY26SU02.json", {**theme, "name": "CY26SU02"})

# ---------- logo ----------
def make_logo(path, size=512):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([8, 8, size - 8, size - 8], radius=110, fill=(255, 255, 255, 255))
    d.rounded_rectangle([30, 30, size - 30, size - 30], radius=92, fill=(31, 78, 121, 255))
    # pin de ubicación
    cx, cy, r = size // 2, int(size * 0.40), int(size * 0.20)
    d.polygon([(cx - int(r * 0.82), cy + int(r * 0.55)), (cx + int(r * 0.82), cy + int(r * 0.55)), (cx, int(size * 0.74))],
              fill=(233, 196, 106, 255))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(233, 196, 106, 255))
    d.ellipse([cx - r // 2, cy - r // 2, cx + r // 2, cy + r // 2], fill=(31, 78, 121, 255))
    # barras de ventas
    base = int(size * 0.86); bw = int(size * 0.07)
    for i, h in enumerate([0.07, 0.11, 0.15]):
        x0 = int(size * 0.33) + i * int(size * 0.12)
        d.rounded_rectangle([x0, base - int(size * h), x0 + bw, base], radius=8, fill=(42, 157, 143, 255))
    im.save(path)
make_logo(f"{SR}/RegisteredResources/{LOGO}")
make_logo(os.path.join(PLANTILLA, LOGO))
print("reporte OK:", len(pages), "páginas,", sum(len(p.visuals) for p in pages), "visuales,", len(set(USED)), "campos")
