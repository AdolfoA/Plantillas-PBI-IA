import json, os, re, uuid, shutil, hashlib
AQUI = os.path.dirname(os.path.abspath(__file__))
PLANTILLA = os.path.dirname(AQUI)
import pandas as pd

NAME = "Ventas_Cobranzas_VE"
ROOT = os.path.join(PLANTILLA, "pbip", NAME)
XLSX_SRC = os.path.join(PLANTILLA, "datos", "Datos_Ventas_Cobranzas_VE.xlsx")
# Ruta que usará Power BI Desktop para leer el Excel (cámbiala a tu equipo)
RUTA_WIN = r"C:\Users\adolf\Downloads\Reporte_Ventas_Cobranzas_Venezuela\Datos_Ventas_Cobranzas_VE.xlsx"
SM = f"{ROOT}/{NAME}.SemanticModel"
RP = f"{ROOT}/{NAME}.Report"
S = "https://developer.microsoft.com/json-schemas/fabric/"

shutil.rmtree(SM, ignore_errors=True)   # solo regenera el modelo; el reporte lo maneja gen_report.py
for d in [f"{SM}/definition/tables", f"{RP}/definition/pages",
          f"{RP}/StaticResources/SharedResources/BaseThemes", f"{RP}/StaticResources/RegisteredResources"]:
    os.makedirs(d, exist_ok=True)

_seed = [0]
def gid():
    _seed[0] += 1
    return str(uuid.UUID(hashlib.md5(f"ve-{_seed[0]}".encode()).hexdigest()))
def hexid(s):
    return hashlib.md5(s.encode()).hexdigest()[:20]
def wjson(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
def wtext(path, txt):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(txt)

def q(name):  # TMDL / identifier quoting
    return name if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name) else "'" + name.replace("'", "''") + "'"

# ======================= PROYECTO =======================
wjson(f"{ROOT}/{NAME}.pbip", {
    "$schema": S + "pbip/pbipProperties/1.0.0/schema.json",
    "version": "1.0",
    "artifacts": [{"report": {"path": f"{NAME}.Report"}}],
    "settings": {"enableAutoRecovery": True}})
wtext(f"{ROOT}/.gitignore", "**/.pbi/localSettings.json\n**/.pbi/cache.abf\n")
for folder, typ in [(SM, "SemanticModel"), (RP, "Report")]:
    wjson(f"{folder}/.platform", {
        "$schema": S + "gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": typ, "displayName": NAME},
        "config": {"version": "2.0", "logicalId": gid()}})
wjson(f"{SM}/definition.pbism", {
    "$schema": S + "item/semanticModel/definitionProperties/1.0.0/schema.json",
    "version": "4.0", "settings": {}})
wjson(f"{RP}/definition.pbir", {
    "$schema": S + "item/report/definitionProperties/2.0.0/schema.json",
    "version": "4.0",
    "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}})

# ======================= MODELO (TMDL) =======================
sheets = pd.read_excel(XLSX_SRC, sheet_name=None, nrows=50)
LATLON = {"Latitud": "Latitude", "Longitud": "Longitude"}
NO_SUM = re.compile(r"(ID$|^Año|^MesNum$|^AñoMesNum$|^RangoOrden$|^DiasCredito$|^Latitud$|^Longitud$|^DescuentoPct$|^MetaMensualUSD$|^LimiteCreditoUSD$|^PrecioUnitarioUSD$|^CostoUnitarioUSD$|^DiasDesdeFactura$|^DiasVencidos$)")
HIDE_IN_FACT = re.compile(r"ID$")
FACTS = {"FactFacturas", "FactVentasDetalle", "FactCobranzas"}
model_cols = {}   # tabla -> set(columnas)

def coltype(series, name):
    if "Fecha" in name: return "dateTime", "type date"
    if pd.api.types.is_integer_dtype(series): return "int64", "Int64.Type"
    if pd.api.types.is_float_dtype(series): return "double", "type number"
    return "string", "type text"

table_order = []
for tname, df in sheets.items():
    table_order.append(tname)
    cols, mtypes = [], []
    for c in df.columns:
        dt, mt = coltype(df[c], c); cols.append((c, dt)); mtypes.append(f'{{"{c}", {mt}}}')
    extra_steps = ""
    last = "Tipos"
    if tname == "DimMunicipio":
        extra_steps = ',\n\t\t\t\t    ConEtiqueta = Table.AddColumn(Tipos, "MunicipioEstado", each [Municipio] & " (" & [Estado] & ")", type text)'
        last = "ConEtiqueta"; cols.append(("MunicipioEstado", "string"))
    model_cols[tname] = {c for c, _ in cols}
    L = [f"table {q(tname)}", f"\tlineageTag: {gid()}"]
    if tname == "DimCalendario": L.append("\tdataCategory: Time")
    L.append("")
    for c, dt in cols:
        L.append(f"\tcolumn {q(c)}")
        L.append(f"\t\tdataType: {dt}")
        if tname == "DimCalendario" and c == "Fecha": L.append("\t\tisKey")
        if dt == "dateTime": L.append("\t\tformatString: dd/mm/yyyy")
        elif c in LATLON: L.append("\t\tformatString: 0.00000")
        elif dt == "double": L.append("\t\tformatString: #,0.00")
        elif dt == "int64": L.append("\t\tformatString: 0")
        if tname in FACTS and HIDE_IN_FACT.search(c) and c != "FacturaID": L.append("\t\tisHidden")
        L.append(f"\t\tlineageTag: {gid()}")
        if c in LATLON: L.append(f"\t\tdataCategory: {LATLON[c]}")
        if c == "Estado" and tname in ("DimEstado",): L.append("\t\tdataCategory: StateOrProvince")
        if c == "UbicacionMapa": L.append("\t\tdataCategory: Place")
        summ = "sum" if dt in ("int64", "double") and not NO_SUM.search(c) else "none"
        L.append(f"\t\tsummarizeBy: {summ}")
        L.append(f"\t\tsourceColumn: {c}")
        if (tname, c) in [("DimCalendario", "Mes"), ("DimCalendario", "MesCorto")]: L.append("\t\tsortByColumn: MesNum")
        if (tname, c) == ("FactFacturas", "RangoAntiguedad"): L.append("\t\tsortByColumn: RangoOrden")
        L.append("")
        if dt == "dateTime": L += ["\t\tannotation UnderlyingDateTimeDataType = Date", ""]
        else: L += ["\t\tannotation SummarizationSetBy = Automatic", ""]
    L += [f"\tpartition {q(tname)} = m", "\t\tmode: import", "\t\tsource =",
          "\t\t\t\tlet",
          "\t\t\t\t    Origen = Excel.Workbook(File.Contents(RutaExcel), null, true),",
          f'\t\t\t\t    Hoja = Origen{{[Item="{tname}",Kind="Sheet"]}}[Data],',
          "\t\t\t\t    Encabezados = Table.PromoteHeaders(Hoja, [PromoteAllScalars=true]),",
          f"\t\t\t\t    Tipos = Table.TransformColumnTypes(Encabezados, {{{', '.join(mtypes)}}}){extra_steps}",
          "\t\t\t\tin",
          f"\t\t\t\t    {last}", "",
          "\tannotation PBI_ResultType = Table", ""]
    wtext(f"{SM}/definition/tables/{tname}.tmdl", "\n".join(L))

# ---- Medidas ----
USD, PCT, INT, DAYS = r"\$#,0", "0.0%", "#,0", "#,0"
MEASURES = [  # (carpeta, nombre, expresión, formato)
 ("Ventas","Ventas Netas","SUM ( FactVentasDetalle[MontoNetoUSD] )",USD),
 ("Ventas","Facturación Total","SUM ( FactFacturas[MontoTotalUSD] )",USD),
 ("Ventas","Costo de Ventas","SUM ( FactVentasDetalle[CostoTotalUSD] )",USD),
 ("Ventas","Margen Bruto","[Ventas Netas] - [Costo de Ventas]",USD),
 ("Ventas","Margen %","DIVIDE ( [Margen Bruto], [Ventas Netas] )",PCT),
 ("Ventas","Unidades Vendidas","SUM ( FactVentasDetalle[Cantidad] )",INT),
 ("Ventas","# Facturas","DISTINCTCOUNT ( FactFacturas[FacturaID] )",INT),
 ("Ventas","Ticket Promedio","DIVIDE ( [Facturación Total], [# Facturas] )",USD),
 ("Ventas","Clientes Activos","DISTINCTCOUNT ( FactFacturas[ClienteID] )",INT),
 ("Ventas","Ventas Año Anterior","CALCULATE ( [Ventas Netas], SAMEPERIODLASTYEAR ( DimCalendario[Fecha] ) )",USD),
 ("Ventas","Crecimiento Ventas %","DIVIDE ( [Ventas Netas] - [Ventas Año Anterior], [Ventas Año Anterior] )",PCT),
 ("Ventas","Ventas Acumuladas Año","TOTALYTD ( [Ventas Netas], DimCalendario[Fecha] )",USD),
 ("Ventas","Meta Ventas","SUMX ( VALUES ( DimCalendario[AñoMes] ), SUM ( DimVendedor[MetaMensualUSD] ) )",USD),
 ("Ventas","Cumplimiento Meta %","DIVIDE ( [Ventas Netas], [Meta Ventas] )",PCT),
 ("Ventas","% Participación Ventas","DIVIDE ( [Ventas Netas], CALCULATE ( [Ventas Netas], ALLSELECTED ( DimMunicipio ), ALLSELECTED ( DimEstado ) ) )",PCT),
 ("Ventas","Ventas Top 10 Municipios",
  "VAR _r = RANKX ( ALLSELECTED ( DimMunicipio[MunicipioEstado] ), [Ventas Netas], , DESC )\nRETURN IF ( _r <= 10, [Ventas Netas] )",USD),
 ("Cobranzas","Cobranza","SUM ( FactCobranzas[MontoCobradoUSD] )",USD),
 ("Cobranzas","Cobranza Año Anterior","CALCULATE ( [Cobranza], SAMEPERIODLASTYEAR ( DimCalendario[Fecha] ) )",USD),
 ("Cobranzas","Crecimiento Cobranza %","DIVIDE ( [Cobranza] - [Cobranza Año Anterior], [Cobranza Año Anterior] )",PCT),
 ("Cobranzas","% Efectividad Cobranza","DIVIDE ( [Cobranza], [Facturación Total] )",PCT),
 ("Cobranzas","Días Promedio de Cobro",
  "DIVIDE (\n    SUMX ( FactCobranzas, FactCobranzas[MontoCobradoUSD] * FactCobranzas[DiasDesdeFactura] ),\n    [Cobranza]\n)",DAYS),
 ("Cartera","Saldo por Cobrar","VAR _s = SUM ( FactFacturas[SaldoUSD] )\nRETURN IF ( _s > 0, _s )",USD),
 ("Cartera","Cartera Vencida","CALCULATE ( SUM ( FactFacturas[SaldoUSD] ), FactFacturas[DiasVencidos] > 0 )",USD),
 ("Cartera","Cartera > 90 días","CALCULATE ( SUM ( FactFacturas[SaldoUSD] ), FactFacturas[DiasVencidos] > 90 )",USD),
 ("Cartera","% Cartera Vencida","DIVIDE ( [Cartera Vencida], [Saldo por Cobrar] )",PCT),
 ("Cartera","Clientes con Deuda Vencida","CALCULATE ( DISTINCTCOUNT ( FactFacturas[ClienteID] ), FactFacturas[DiasVencidos] > 0 )",INT),
 ("Cartera","Saldo a la Fecha",
  "VAR _f = MAX ( DimCalendario[Fecha] )\nVAR _fact = CALCULATE ( SUM ( FactFacturas[MontoTotalUSD] ), REMOVEFILTERS ( DimCalendario ), DimCalendario[Fecha] <= _f )\nVAR _cob = CALCULATE ( SUM ( FactCobranzas[MontoCobradoUSD] ), REMOVEFILTERS ( DimCalendario ), DimCalendario[Fecha] <= _f )\nRETURN _fact - _cob",USD),
 ("Cartera","DSO (días)",
  "VAR _f = MAX ( DimCalendario[Fecha] )\nVAR _fact90 = CALCULATE ( [Facturación Total], DATESINPERIOD ( DimCalendario[Fecha], _f, -90, DAY ) )\nRETURN DIVIDE ( [Saldo a la Fecha], _fact90 ) * 90",DAYS),
 ("Mapas","Color Cartera",
  'SWITCH (\n    TRUE (),\n    ISBLANK ( [Saldo por Cobrar] ), "#B0B7C3",\n    [% Cartera Vencida] > 0.50, "#C0392B",\n    [% Cartera Vencida] > 0.30, "#F39C12",\n    "#27AE60"\n)',None),
 ("Mapas","Color Crecimiento",'IF ( [Crecimiento Ventas %] >= 0, "#1F77B4", "#D62728" )',None),
 ("Mapas","Tooltip Ubicación",'SELECTEDVALUE ( DimMunicipio[MunicipioEstado], SELECTEDVALUE ( DimEstado[Estado], "Venezuela" ) )',None),
 ("Mapas","Fecha de Corte",'"Datos al 26/11/2026 · Cifras en USD"',None),
]
measure_names = [m[1] for m in MEASURES]
assert len(set(measure_names)) == len(measure_names)
L = ["table _Medidas", f"\tlineageTag: {gid()}", ""]
for folder, n, expr, fmt in MEASURES:
    lines = expr.split("\n")
    if len(lines) == 1:
        L.append(f"\tmeasure {q(n)} = {expr}")
    else:
        L.append(f"\tmeasure {q(n)} =")
        L += ["\t\t\t" + ln for ln in lines]
    if fmt: L.append(f"\t\tformatString: {fmt}")
    L.append(f"\t\tdisplayFolder: {folder}")
    L.append(f"\t\tlineageTag: {gid()}")
    L.append("")
L += ["\tcolumn Orden", "\t\tdataType: int64", "\t\tisHidden", "\t\tformatString: 0",
      f"\t\tlineageTag: {gid()}", "\t\tsummarizeBy: none", "\t\tsourceColumn: Orden", "",
      "\t\tannotation SummarizationSetBy = Automatic", "",
      "\tpartition _Medidas = m", "\t\tmode: import", "\t\tsource =",
      "\t\t\t\tlet", "\t\t\t\t    Origen = #table(type table [Orden = Int64.Type], {})", "\t\t\t\tin", "\t\t\t\t    Origen", "",
      "\tannotation PBI_ResultType = Table", ""]
wtext(f"{SM}/definition/tables/_Medidas.tmdl", "\n".join(L))
table_order.append("_Medidas")

RELS = [("DimMunicipio.EstadoID", "DimEstado.EstadoID"),
        ("DimCliente.MunicipioID", "DimMunicipio.MunicipioID")]
for f in ["FactFacturas", "FactVentasDetalle", "FactCobranzas"]:
    RELS += [(f"{f}.ClienteID", "DimCliente.ClienteID"), (f"{f}.VendedorID", "DimVendedor.VendedorID")]
RELS += [("FactVentasDetalle.ProductoID", "DimProducto.ProductoID"),
         ("FactFacturas.Fecha", "DimCalendario.Fecha"),
         ("FactVentasDetalle.Fecha", "DimCalendario.Fecha"),
         ("FactCobranzas.FechaCobro", "DimCalendario.Fecha")]
R = []
for a, b in RELS:
    R += [f"relationship {gid()}", f"\tfromColumn: {a}", f"\ttoColumn: {b}", ""]
wtext(f"{SM}/definition/relationships.tmdl", "\n".join(R))

wtext(f"{SM}/definition/expressions.tmdl",
      f'expression RutaExcel = "{RUTA_WIN}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n'
      f"\tlineageTag: {gid()}\n\n\tannotation PBI_ResultType = Text\n")
wtext(f"{SM}/definition/database.tmdl", "database\n\tcompatibilityLevel: 1600\n")
M = ["model Model", "\tculture: en-US", "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
     "\tsourceQueryCulture: es-VE", "\tdataAccessOptions", "\t\tlegacyRedirects", "\t\treturnErrorValuesAsNull", "",
     "annotation __PBI_TimeIntelligenceEnabled = 0", "",
     "annotation PBI_QueryOrder = " + json.dumps(["RutaExcel"] + table_order, ensure_ascii=False), "",
     'annotation PBI_ProTooling = ["DevMode"]', ""]
M += [f"ref table {q(t)}" for t in table_order] + [""]
wtext(f"{SM}/definition/model.tmdl", "\n".join(M))

json.dump({"cols": {k: sorted(v) for k, v in model_cols.items()}, "measures": measure_names},
          open(os.path.join(AQUI, "model_index.json"), "w"), ensure_ascii=False)
print("modelo OK:", len(table_order), "tablas,", len(MEASURES), "medidas,", len(RELS), "relaciones")
