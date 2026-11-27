# PBI-001 · Ventas y Cobranzas con Geolocalización – Venezuela

| Campo | Valor |
|---|---|
| **ID** | PBI-001 |
| **Versión** | 1.0 (27/11/2026) |
| **Estado** | ✅ Probado en Power BI Desktop |
| **Formato** | PBIP: modelo semántico TMDL + reporte PBIR |
| **Etiquetas** | ventas · cobranzas · cuentas por cobrar · geolocalización · Azure Maps · Venezuela · estados · municipios · KPI · modelo estrella |
| **Detalle técnico** | `plantilla.json` (tablas, columnas, relaciones, medidas con DAX y visuales con roles) |

## 1. Para qué sirve
Reporte comercial estándar de **ventas, cobranza y cartera** con **mapas de Venezuela a nivel estado y municipio**. Sirve como base para:
- Reportes comerciales con análisis geográfico (dónde se vende, dónde está la deuda).
- Seguimiento de cobranza, antigüedad de saldos y DSO por zona.
- Desempeño de vendedores contra su meta.
- Conectar un ERP real (SAP S/4HANA, Business One u otro) sin cambiar el modelo ni los tableros.

## 2. Características clave
- **Geografía completa de Venezuela:** 24 entidades (23 estados + Distrito Capital) y 335 municipios con latitud y longitud de la capital municipal, más código ISO por estado y región. *Las coordenadas son aproximadas y no oficiales.*
- **Modelo estrella** con dimensión geográfica jerárquica: Estado › Municipio › Cliente.
- **32 medidas DAX** en carpetas: Ventas, Cobranzas, Cartera y Mapas.
- **4 tableros** con 6 segmentadores sincronizados por página, incluido Municipio con buscador.
- **Mapas Azure Maps** de burbujas (por estado, municipio y cliente) y un mapa de calor de cartera vencida.
- **Fuente parametrizada:** el parámetro `RutaExcel` permite cambiar el origen.
- **Estilo corporativo:** encabezado con logo, tema propio, tarjetas con borde redondeado y sombra.

## 3. Modelo de datos

```
DimEstado ─1:*─ DimMunicipio ─1:*─ DimCliente ─1:*─┬─ FactFacturas
                                                   ├─ FactVentasDetalle ─*:1─ DimProducto
                                                   └─ FactCobranzas
DimVendedor ─1:*─ (las 3 tablas de hechos)
DimCalendario[Fecha] ─1:*─ FactFacturas[Fecha] · FactVentasDetalle[Fecha] · FactCobranzas[FechaCobro]
```

| Tabla | Tipo | Columnas principales |
|---|---|---|
| DimEstado | Geografía | EstadoID, Estado *(StateOrProvince)*, CodigoISO, Capital, Region, Latitud, Longitud, UbicacionMapa *(Place)* |
| DimMunicipio | Geografía | MunicipioID, EstadoID, Municipio, CapitalMunicipal, Latitud, Longitud, **MunicipioEstado** *(columna calculada en M: "Municipio (Estado)")* |
| DimCliente | Dimensión | ClienteID, Cliente, RIF, Segmento, MunicipioID, Latitud/Longitud *(ubicación aproximada del cliente)*, DiasCredito, LimiteCreditoUSD |
| DimVendedor | Dimensión | VendedorID, Vendedor, Region, MetaMensualUSD |
| DimProducto | Dimensión | ProductoID, Producto, Categoria, PrecioUnitarioUSD, CostoUnitarioUSD |
| DimCalendario | Fechas (marcada) | Fecha *(clave)*, Año, MesNum, Mes, MesCorto, Trimestre, AñoMes, AñoMesNum, DiaSemana |
| FactFacturas | Hecho (encabezado) | FacturaID, Fecha, FechaVencimiento, ClienteID, VendedorID, CondicionPago, Montos, CobradoUSD, SaldoUSD, DiasVencidos, RangoAntiguedad, RangoOrden |
| FactVentasDetalle | Hecho (líneas) | FacturaID, Fecha, ClienteID, VendedorID, ProductoID, Cantidad, Precio, Descuento, MontoNetoUSD, CostoTotalUSD |
| FactCobranzas | Hecho | CobroID, FacturaID, FechaCobro, ClienteID, VendedorID, MontoCobradoUSD, FormaPago, DiasDesdeFactura |

Las tablas de hechos no se relacionan entre sí, y no hay relación entre DimCliente[EstadoID] y DimEstado, para no crear dos caminos de filtro. La auto fecha/hora está desactivada.

## 4. Medidas (32)
- **Ventas:** Ventas Netas, Facturación Total, Costo de Ventas, Margen Bruto, Margen %, Unidades Vendidas, # Facturas, Ticket Promedio, Clientes Activos, Ventas Año Anterior, Crecimiento Ventas %, Ventas Acumuladas Año, Meta Ventas, Cumplimiento Meta %, % Participación Ventas, Ventas Top 10 Municipios.
- **Cobranzas:** Cobranza, Cobranza Año Anterior, Crecimiento Cobranza %, % Efectividad Cobranza, Días Promedio de Cobro.
- **Cartera:** Saldo por Cobrar, Cartera Vencida, Cartera > 90 días, % Cartera Vencida, Clientes con Deuda Vencida, Saldo a la Fecha, DSO (días).
- **Mapas y apoyo:** Color Cartera, Color Crecimiento, Tooltip Ubicación, Fecha de Corte.

El DAX completo de cada medida está en `plantilla.json` › `modelo.medidas`.

## 5. Tableros (lienzo 1280×720)
Todas las páginas tienen el mismo encabezado (logo, título y fecha de corte) y estos segmentadores: **Año · Mes · Región · Estado · Municipio · Segmento**.

| Página | Contenido |
|---|---|
| **1. Resumen ejecutivo** | 6 KPIs · combo Ventas (columnas) vs. Cobranza (línea) por mes · mapa de burbujas por estado (color = región) · barras por región · dona por categoría |
| **2. Ventas geográficas** | 6 KPIs · mapa grande por municipio (tamaño = ventas, color = región) · Top 10 municipios · matriz Región › Estado › Municipio |
| **3. Cobranzas y cartera** | 6 KPIs · mapa de calor de cartera vencida por cliente · antigüedad de saldos · cobranza mensual por forma de pago |
| **4. Clientes y vendedores** | mapa de clientes por segmento · tabla de vendedores vs. meta · principales deudores · dispersión ventas vs. % vencido |

## 6. Estilo visual (para replicar en otros reportes)
- **Paleta de datos:** `#1F4E79` azul, `#2A9D8F` verde azulado, `#E9C46A` dorado, `#F4A261` naranja, `#E76F51` rojo coral, `#4BA3C3` celeste…
- **Página:** fondo `#EEF2F7`. **Contenedores:** blancos, borde `#DCE3EC`, radio 10, sombra suave, título Segoe UI Semibold 12.
- **Encabezado:** banda `#14365D` de 68 px, logo de 52 px, título blanco de 17 pt y subtítulo de página en dorado.
- **Grilla:** margen 16 px y separación 10 px · encabezado y=0 (68 px) · segmentadores y=74 (62 px) · KPIs y=142 (112 px) · contenido desde y=262.
- **KPIs:** un solo `cardVisual` de varios valores (6 valores) con barra de acento verde azulado.

## 7. Cómo reutilizar esta plantilla
1. **Con otros datos del mismo tipo:** respeta las columnas de cada hoja del Excel, o cambia en Power Query el origen de cada tabla (por ejemplo, una vista CDS de S/4HANA vía OData) manteniendo los nombres de columna.
2. **Para otro tema con mapa de Venezuela:** reutiliza `DimEstado`, `DimMunicipio`, los CSV de coordenadas y el estilo. Cambia los hechos y las medidas.
3. **Para regenerar todo por código:** en `generadores/`, `geo_ve.py` tiene la geografía, `gen.py` los datos de ejemplo, `gen_pbip.py` el modelo TMDL y `gen_report.py` los tableros PBIR. Ajusta las rutas al inicio de cada script.
4. **Conectar SAP S/4HANA:** la ruta recomendada es OData con vistas CDS (`I_BillingDocument`, `I_BillingDocumentItem`, `I_OperationalAcctgDocItem`, `I_Customer`, `I_Product`). La región del cliente se relaciona con el estado, y la ciudad con la capital municipal.

## 8. Lecciones aprendidas (PBIR/PBIP)
- `report.json` **no** admite `layoutOptimization`.
- Combo `lineClusteredColumnComboChart`: roles **Category / Y / Y2**. Con `ColumnY`/`LineY` el visual queda vacío.
- Tarjetas: `cardVisual` con rol **Data**.
- `azureMap`: **Y** = latitud, **X** = longitud, **Size**, **Series** (leyenda) y **Tooltips** (solo medidas). No usar `map`/`filledMap` (Bing, en retiro).
- Las burbujas escalan contra la mayor: para achicarlas, ajusta `bubbleRadius`; reducir los montos no basta.
- Tarjeta de 6 valores: alto mínimo 112 px. Segmentador desplegable: alto mínimo 62 px.
- Hay municipios con el mismo nombre en varios estados: usa la etiqueta "Municipio (Estado)".
- El base theme tiene que existir en `StaticResources/SharedResources/BaseThemes/` y estar declarado en `resourcePackages`.
- Versiones: `version.json` 2.0.0; `.pbir` y `.pbism` 4.0; `model.tmdl` con `defaultPowerBIDataSourceVersion: powerBI_V3`.
- Después de editar los archivos: cerrar Desktop **sin guardar**, reabrir el `.pbip` y pulsar **Actualizar** la primera vez.

## 9. Archivos de la plantilla
```
plantillas/PBI-001_Geolocalizacion/
├── PLANTILLA.md                 ← esta ficha
├── plantilla.json               ← manifiesto técnico completo
├── logo_distribuidora_demo.png
├── pbip/Ventas_Cobranzas_VE/    ← proyecto Power BI (abrir Ventas_Cobranzas_VE.pbip)
├── datos/
│   ├── Datos_Ventas_Cobranzas_VE.xlsx
│   ├── Venezuela_Estados_Coordenadas.csv
│   ├── Venezuela_Municipios_Coordenadas.csv
│   ├── Medidas_DAX.dax
│   └── GUIA_construccion_manual.md
└── generadores/                 ← regeneran datos, modelo y reporte (ver README)
    ├── geo_ve.py · gen.py · gen_pbip.py · gen_report.py
```

## 10. Historial
| Versión | Fecha | Cambios |
|---|---|---|
| 1.0 | 27/11/2026 | Versión inicial: 4 tableros, segmentador por municipio, datos de $5 a $5.000 por factura y máximo $30.000 por municipio, burbujas reducidas |
