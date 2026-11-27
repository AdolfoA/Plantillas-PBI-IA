import os
AQUI = os.path.dirname(os.path.abspath(__file__))
PLANTILLA = os.path.dirname(AQUI)
import random, datetime as dt
import numpy as np, pandas as pd
from geo_ve import ESTADOS, MUNICIPIOS

random.seed(42); np.random.seed(42)
OUT = os.path.join(PLANTILLA, "datos") + os.sep
CORTE = dt.date(2026, 11, 26)          # fecha de corte de la cartera
INICIO = dt.date(2025, 1, 1)

# ---------- Geografía ----------
est_rows, mun_rows = [], []
for i, (e, iso, cap, reg, lat, lon, pob) in enumerate(ESTADOS, 1):
    est_rows.append(dict(EstadoID=i, Estado=e, CodigoISO=iso, Capital=cap, Region=reg,
                         Latitud=lat, Longitud=lon, UbicacionMapa=f"{e}, Venezuela"))
dim_estado = pd.DataFrame(est_rows)
eid = dict(zip(dim_estado.Estado, dim_estado.EstadoID))
mid = 0
for e, *_ in ESTADOS:
    for (m, capm, lat, lon) in MUNICIPIOS[e]:
        mid += 1
        mun_rows.append(dict(MunicipioID=mid, EstadoID=eid[e], Estado=e, Municipio=m,
                             CapitalMunicipal=capm, Latitud=lat, Longitud=lon,
                             UbicacionMapa=f"{capm}, {m}, {e}, Venezuela"))
dim_mun = pd.DataFrame(mun_rows)

# ---------- Vendedores (uno o dos por región) ----------
nombres = ["Carlos Pérez","María González","José Rodríguez","Ana Martínez","Luis Hernández",
           "Carmen López","Pedro Díaz","Gabriela Rojas","Miguel Sánchez","Daniela Torres",
           "Jorge Ramírez","Valentina Flores","Andrés Medina","Patricia Castillo"]
regiones = dim_estado.Region.unique().tolist()
vend, k = [], 0
for r in regiones:
    n = 2 if r in ("Capital","Central","Zuliana","Oriental","Centro-Occidental") else 1
    for _ in range(n):
        vend.append(dict(VendedorID=k+1, Vendedor=nombres[k], Region=r,
                         MetaMensualUSD=random.choice([4000,5000,6000,7000,8000])))
        k += 1
dim_vend = pd.DataFrame(vend)

# ---------- Productos ----------
cat = {
 "Alimentos": [("Harina de maíz 1kg",1.10),("Arroz 1kg",1.25),("Pasta 1kg",1.40),("Aceite 1L",3.20),("Café 500g",5.50),("Azúcar 1kg",1.30)],
 "Bebidas": [("Refresco 2L",2.10),("Agua mineral 1.5L",0.90),("Jugo 1L",2.40),("Malta 355ml",0.80)],
 "Limpieza": [("Detergente 1kg",3.80),("Cloro 1L",1.20),("Jabón en barra",0.85),("Lavaplatos 500ml",1.90)],
 "Cuidado personal": [("Champú 400ml",4.20),("Crema dental 100ml",1.80),("Papel higiénico x4",2.60),("Desodorante",3.40)],
}
prods, p = [], 0
for c, items in cat.items():
    for n, precio in items:
        p += 1
        prods.append(dict(ProductoID=p, Producto=n, Categoria=c, PrecioUnitarioUSD=precio,
                          CostoUnitarioUSD=round(precio*random.uniform(0.62,0.78),2)))
dim_prod = pd.DataFrame(prods)

# ---------- Clientes ----------
pob = {e[0]: e[6] for e in ESTADOS}
capital_mun = {e[0]: e[2] for e in ESTADOS}
pref = ["Comercial","Inversiones","Distribuidora","Abastos","Supermercado","Bodegón","Mayorista","Farmacia"]
suf = ["El Llano","La Esperanza","Los Andes","del Lago","Oriente","Caribe","Bolívar","San José",
       "La Victoria","Santa Rosa","El Sol","Las Palmas","Guaicaipuro","La Candelaria","Tepuy","Araguaney"]
clientes, cid = [], 0
seg_w = {"Minorista":.5,"Mayorista":.25,"Distribuidor":.15,"Corporativo":.10}
for _, m in dim_mun.iterrows():
    w = pob[m.Estado] / len(MUNICIPIOS[m.Estado])
    es_cap = m.CapitalMunicipal == capital_mun[m.Estado] or m.Estado in ("Distrito Capital","Miranda","Carabobo","Zulia","Lara","Aragua")
    n = max(1, int(round(w * (14 if es_cap else 5) + np.random.poisson(1))))
    for _ in range(n):
        cid += 1
        seg = random.choices(list(seg_w), weights=seg_w.values())[0]
        dias = {"Minorista":random.choice([0,0,15]),"Mayorista":random.choice([15,30]),
                "Distribuidor":random.choice([30,45]),"Corporativo":random.choice([30,45,60])}[seg]
        clientes.append(dict(
            ClienteID=cid, Cliente=f"{random.choice(pref)} {random.choice(suf)} {cid:04d} C.A.",
            RIF=f"J-{random.randint(30000000,50999999)}-{random.randint(0,9)}",
            Segmento=seg, MunicipioID=m.MunicipioID, EstadoID=m.EstadoID,
            Estado=m.Estado, Municipio=m.Municipio,
            Latitud=round(m.Latitud + np.random.normal(0,0.03),5),
            Longitud=round(m.Longitud + np.random.normal(0,0.03),5),
            DiasCredito=dias,
            LimiteCreditoUSD={"Minorista":500,"Mayorista":2000,"Distribuidor":5000,"Corporativo":8000}[seg]))
dim_cli = pd.DataFrame(clientes)
reg_estado = dict(zip(dim_estado.Estado, dim_estado.Region))
vend_por_reg = dim_vend.groupby("Region").VendedorID.apply(list).to_dict()
dim_cli["VendedorID"] = [random.choice(vend_por_reg[reg_estado[e]]) for e in dim_cli.Estado]

# Comportamiento de pago por región (riesgo)
riesgo = {"Capital":.05,"Central":.07,"Centro-Occidental":.08,"Zuliana":.12,"Andina":.08,
          "Los Llanos":.13,"Oriental":.11,"Insular":.07,"Guayana":.15}

# ---------- Facturas, detalle y cobranzas ----------
dias_total = (CORTE - INICIO).days + 1
seg_freq = {"Minorista":1.2,"Mayorista":2.5,"Distribuidor":3.5,"Corporativo":2.5}   # facturas/mes
seg_qty = {"Minorista":(5,40),"Mayorista":(30,200),"Distribuidor":(80,400),"Corporativo":(50,300)}
fact, det, cob = [], [], []
fn = cn = 0
formas = ["Transferencia","Pago Móvil","Zelle","Efectivo USD","Punto de venta"]
seg_mult = {"Minorista":1.0,"Mayorista":2.5,"Distribuidor":4.0,"Corporativo":3.0}
MIN_TOT, MAX_TOT, TOPE_MUN = 5.0, 5000.0, 30000.0
cand = []   # facturas candidatas: (cliente, fecha, lineas, neto, total)
for _, c in dim_cli.iterrows():
    n_fact = np.random.poisson(seg_freq[c.Segmento] * dias_total / 30.4 * random.uniform(.5,1.3))
    for _ in range(n_fact):
        d = INICIO + dt.timedelta(days=int(dias_total * random.random() ** 0.85))  # tendencia creciente
        objetivo = float(np.clip(np.random.lognormal(3.7, 1.0) * seg_mult[c.Segmento], MIN_TOT, MAX_TOT)) / 1.16
        k = random.randint(1, 4)
        partes = np.random.dirichlet(np.ones(k))
        lin, neto = [], 0
        for pr, w in zip(random.sample(prods, k), partes):
            precio = round(pr["PrecioUnitarioUSD"] * random.uniform(.97,1.05) * (1.04 if d.year == 2026 else 1),2)
            qty = max(1, int(round(objetivo * w / precio)))
            desc = 0.05 if c.Segmento in ("Distribuidor","Corporativo") else (0.02 if qty > 100 else 0)
            lin.append([pr, qty, precio, desc]); neto += qty*precio*(1-desc)
        while neto * 1.16 < MIN_TOT:                 # mínimo $5
            lin[0][1] += 1; neto = sum(q*p*(1-ds) for _, q, p, ds in lin)
        while neto * 1.16 > MAX_TOT:                 # máximo $5.000
            for l in lin: l[1] = max(1, int(l[1]*0.9))
            neto = sum(q*p*(1-ds) for _, q, p, ds in lin)
        cand.append((c, d, lin, round(neto,2)))

# tope por municipio: presupuesto entre $4.000 y $30.000 según peso del municipio
mun_pob = {r.MunicipioID: pob[r.Estado] / len(MUNICIPIOS[r.Estado]) * (3 if r.CapitalMunicipal == capital_mun[r.Estado] else 1)
           for _, r in dim_mun.iterrows()}
mx = max(mun_pob.values())
presupuesto = {m: min(TOPE_MUN, 4000 + 26000 * (v / mx) ** 0.5 * random.uniform(.85, 1.0)) for m, v in mun_pob.items()}
random.shuffle(cand)
acum = {}
kept = []
for c, d, lin, neto in cand:
    tot = round(neto * 1.16, 2)
    if acum.get(c.MunicipioID, 0) + tot <= presupuesto[c.MunicipioID]:
        acum[c.MunicipioID] = acum.get(c.MunicipioID, 0) + tot
        kept.append((c, d, lin, neto))
kept.sort(key=lambda x: x[1])

for c, d, lin, neto in kept:
    fn += 1
    venc = d + dt.timedelta(days=int(c.DiasCredito))
    fid = f"FAC-{fn:06d}"
    for pr, q, precio, desc in lin:
        det.append(dict(FacturaID=fid, Fecha=d, ClienteID=c.ClienteID, VendedorID=c.VendedorID,
                        ProductoID=pr["ProductoID"], Cantidad=q, PrecioUnitarioUSD=precio,
                        DescuentoPct=desc, MontoNetoUSD=round(q*precio*(1-desc),2),
                        CostoTotalUSD=round(q*pr["CostoUnitarioUSD"],2)))
    neto = round(sum(round(q*p*(1-ds),2) for _, q, p, ds in lin), 2)
    iva = round(neto*0.16,2); total = round(neto+iva,2)
    fact.append(dict(FacturaID=fid, Fecha=d, FechaVencimiento=venc, ClienteID=c.ClienteID,
                     VendedorID=c.VendedorID,
                     CondicionPago="Contado" if c.DiasCredito == 0 else f"Crédito {c.DiasCredito} días",
                     MontoNetoUSD=neto, IVAUSD=iva, MontoTotalUSD=total))
    # cobranza
    r = riesgo[reg_estado[c.Estado]]
    if c.DiasCredito == 0:
        pagos = [(d, total)]
    else:
        u = random.random()
        retraso = int(np.random.gamma(2, 6)) - 5
        if u < r:
            pagos = []
        elif u < r + .15:
            p1 = round(total*random.uniform(.3,.7),2)
            pagos = [(venc + dt.timedelta(days=retraso), p1)]
            if random.random() < .5:
                pagos.append((venc + dt.timedelta(days=retraso+random.randint(15,60)), round(total-p1,2)))
        else:
            pagos = [(venc + dt.timedelta(days=retraso), total)]
    for fp, monto in pagos:
        fp = max(fp, d)
        if fp > CORTE: continue
        cn += 1
        cob.append(dict(CobroID=f"COB-{cn:06d}", FacturaID=fid, FechaCobro=fp, ClienteID=c.ClienteID,
                        VendedorID=c.VendedorID, MontoCobradoUSD=monto,
                        FormaPago=random.choices(formas, weights=[35,25,15,15,10])[0],
                        DiasDesdeFactura=(fp-d).days))
facturas = pd.DataFrame(fact).sort_values("Fecha").reset_index(drop=True)
detalle = pd.DataFrame(det).sort_values(["Fecha","FacturaID"]).reset_index(drop=True)
cobranzas = pd.DataFrame(cob).sort_values("FechaCobro").reset_index(drop=True)

# saldo y antigüedad a la fecha de corte (columnas de apoyo)
cobrado = cobranzas.groupby("FacturaID").MontoCobradoUSD.sum()
facturas["CobradoUSD"] = facturas.FacturaID.map(cobrado).fillna(0).round(2)
facturas["SaldoUSD"] = (facturas.MontoTotalUSD - facturas.CobradoUSD).clip(lower=0).round(2)
facturas["DiasVencidos"] = [max(0,(CORTE - v).days) if s > 0 else 0 for v, s in zip(facturas.FechaVencimiento, facturas.SaldoUSD)]
def rango(s, dv):
    if s <= 0: return "Pagada"
    if dv == 0: return "Por vencer"
    if dv <= 30: return "1-30 días"
    if dv <= 60: return "31-60 días"
    if dv <= 90: return "61-90 días"
    return "Más de 90 días"
facturas["RangoAntiguedad"] = [rango(s, dv) for s, dv in zip(facturas.SaldoUSD, facturas.DiasVencidos)]
orden={"Pagada":0,"Por vencer":1,"1-30 días":2,"31-60 días":3,"61-90 días":4,"Más de 90 días":5}
facturas["RangoOrden"] = facturas.RangoAntiguedad.map(orden)

# ---------- Calendario ----------
meses = ["Enero","Febrero","Marzo","Abril","Mayo","Junio","Julio","Agosto","Septiembre","Octubre","Noviembre","Diciembre"]
fechas = pd.date_range(INICIO, dt.date(2026,12,31))
cal = pd.DataFrame({"Fecha": fechas.date})
cal["Año"] = fechas.year; cal["MesNum"] = fechas.month
cal["Mes"] = [meses[m-1] for m in fechas.month]; cal["MesCorto"] = cal.Mes.str[:3]
cal["Trimestre"] = "T" + fechas.quarter.astype(str)
cal["AñoMes"] = fechas.strftime("%Y-%m"); cal["AñoMesNum"] = fechas.year*100 + fechas.month
cal["DiaSemana"] = [["Lunes","Martes","Miércoles","Jueves","Viernes","Sábado","Domingo"][d] for d in fechas.dayofweek]

# ---------- Exportar ----------
hojas = {"DimEstado":dim_estado,"DimMunicipio":dim_mun,"DimCliente":dim_cli,"DimVendedor":dim_vend,
         "DimProducto":dim_prod,"DimCalendario":cal,"FactFacturas":facturas,
         "FactVentasDetalle":detalle,"FactCobranzas":cobranzas}
from openpyxl.utils import get_column_letter
from openpyxl.styles import Font, PatternFill
with pd.ExcelWriter(OUT+"Datos_Ventas_Cobranzas_VE.xlsx", engine="openpyxl") as xw:
    for n, df in hojas.items():
        df.to_excel(xw, sheet_name=n, index=False)
        ws = xw.sheets[n]
        ws.freeze_panes = "A2"
        for j, col in enumerate(df.columns, 1):
            ws.cell(1,j).font = Font(bold=True, color="FFFFFF")
            ws.cell(1,j).fill = PatternFill("solid", fgColor="1F4E79")
            w = max(len(str(col)), *(len(str(v)) for v in df[col].head(200))) + 2
            ws.column_dimensions[get_column_letter(j)].width = min(w, 45)
            if "Fecha" in col:
                for row in ws.iter_rows(min_row=2, min_col=j, max_col=j):
                    for cell in row: cell.number_format = "yyyy-mm-dd"
        ws.auto_filter.ref = ws.dimensions
dim_estado.to_csv(OUT+"Venezuela_Estados_Coordenadas.csv", index=False, encoding="utf-8-sig")
dim_mun.to_csv(OUT+"Venezuela_Municipios_Coordenadas.csv", index=False, encoding="utf-8-sig")

for n, df in hojas.items(): print(f"{n:18s} {len(df):>7,} filas")
print("Ventas totales USD:", round(facturas.MontoTotalUSD.sum()), " Cobrado:", round(cobranzas.MontoCobradoUSD.sum()),
      " Saldo:", round(facturas.SaldoUSD.sum()))
print(facturas.groupby("RangoAntiguedad").SaldoUSD.sum().round())
