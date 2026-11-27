# Reporte de Ventas y Cobranzas con Geolocalización – Venezuela

Proyecto de ejemplo para Power BI con **datos inventados** (ene-2025 a nov-2026, montos en USD).
La geografía sí es real: los **23 estados + Distrito Capital** y los **335 municipios** de Venezuela,
cada uno con latitud y longitud.

## Contenido de la carpeta

| Archivo | Para qué sirve |
|---|---|
| `Datos_Ventas_Cobranzas_VE.xlsx` | El modelo completo: 9 hojas (dimensiones y hechos) |
| `Venezuela_Estados_Coordenadas.csv` | Estados con código ISO, capital, región y coordenadas (reutilizable en otros proyectos) |
| `Venezuela_Municipios_Coordenadas.csv` | 335 municipios con capital municipal y coordenadas |
| `Medidas_DAX.dax` | 30 medidas listas para pegar |
| `LEEME_Guia_Reporte_Power_BI.md` | Esta guía |

> **Sobre las coordenadas:** cada municipio está ubicado en su **capital municipal** (punto aproximado, WGS84).
> Funciona muy bien para mapas de burbujas y de calor. Si después quieres colorear el área de cada municipio,
> necesitas un archivo de límites (TopoJSON/GeoJSON). Abajo está la sección "Shape Map".
> El Territorio Insular Miranda y las Dependencias Federales no tienen municipios, así que no están incluidos.

## Modelo de datos

| Tabla | Filas | Descripción |
|---|---|---|
| DimEstado | 24 | Estado, CodigoISO (VE-A…VE-Z), Capital, Región, Latitud, Longitud, UbicacionMapa |
| DimMunicipio | 335 | Municipio, CapitalMunicipal, EstadoID, Latitud, Longitud, UbicacionMapa |
| DimCliente | 656 | Cliente, RIF, Segmento, Municipio, coordenadas de cada cliente, días de crédito, límite de crédito |
| DimVendedor | 14 | Vendedor, Región, Meta mensual |
| DimProducto | 18 | Producto, Categoría, precio y costo |
| DimCalendario | 730 | Fechas 2025-2026 |
| FactFacturas | ~27 mil | Encabezado de factura: monto, IVA, vencimiento, saldo, días vencidos, rango de antigüedad |
| FactVentasDetalle | ~81 mil | Líneas de factura por producto (cantidad, precio, descuento, costo) |
| FactCobranzas | ~25 mil | Cobros: fecha, monto, forma de pago (Transferencia, Pago Móvil, Zelle, Efectivo USD, Punto de venta) |

**Fecha de corte de la cartera:** 26-11-2026. Las columnas `SaldoUSD`, `DiasVencidos` y `RangoAntiguedad` están calculadas a esa fecha.

## Paso a paso para armar el reporte (≈ 30–40 min)

### 1. Cargar los datos
1. Power BI Desktop → **Inicio › Obtener datos › Libro de Excel** → elige `Datos_Ventas_Cobranzas_VE.xlsx`.
2. Marca las **9 hojas** → **Transformar datos**.
3. En Power Query revisa los tipos: `Latitud`/`Longitud` = **Número decimal**, columnas `Fecha…` = **Fecha**, montos = **Número decimal**. Después: **Cerrar y aplicar**.

### 2. Relaciones (Vista de modelo)
Borra las relaciones que Power BI haya creado por su cuenta y deja solo estas (todas **1 a varios, dirección única**):

| Desde (1) | Hacia (*) |
|---|---|
| DimEstado[EstadoID] | DimMunicipio[EstadoID] |
| DimMunicipio[MunicipioID] | DimCliente[MunicipioID] |
| DimCliente[ClienteID] | FactFacturas[ClienteID] |
| DimCliente[ClienteID] | FactVentasDetalle[ClienteID] |
| DimCliente[ClienteID] | FactCobranzas[ClienteID] |
| DimVendedor[VendedorID] | FactFacturas / FactVentasDetalle / FactCobranzas [VendedorID] |
| DimProducto[ProductoID] | FactVentasDetalle[ProductoID] |
| DimCalendario[Fecha] | FactFacturas[Fecha] |
| DimCalendario[Fecha] | FactVentasDetalle[Fecha] |
| DimCalendario[Fecha] | FactCobranzas[FechaCobro] |

No relaciones `DimCliente[EstadoID]` con `DimEstado`, porque Power BI quedaría con dos caminos posibles entre las mismas tablas. El filtro por estado ya llega a los clientes a través de DimMunicipio.

### 3. Ajustes del modelo
- **DimCalendario** → clic derecho › *Marcar como tabla de fechas* → columna `Fecha`.
- `DimCalendario[Mes]` → *Ordenar por columna* → `MesNum`. `FactFacturas[RangoAntiguedad]` → ordenar por `RangoOrden`.
- **Categoría de datos** (pestaña *Herramientas de columnas*):
  - `DimEstado[Latitud]`, `DimMunicipio[Latitud]`, `DimCliente[Latitud]` → **Latitud**
  - `DimEstado[Longitud]`, `DimMunicipio[Longitud]`, `DimCliente[Longitud]` → **Longitud**
  - `DimEstado[Estado]` → **Estado o provincia**
  - `DimEstado[UbicacionMapa]`, `DimMunicipio[UbicacionMapa]` → **Lugar**
- En todas las columnas de Latitud y Longitud pon *Resumen* = **No resumir**.
- Oculta las columnas ID de las tablas de hechos (clic derecho › *Ocultar en la vista de informe*).

### 4. Medidas
Sigue las instrucciones que vienen al inicio de `Medidas_DAX.dax`: creas la tabla `_Medidas`, abres la Vista de consultas DAX, pegas el archivo y le das a *Actualizar modelo*.
Formatos sugeridos: montos en **moneda USD sin decimales**, porcentajes en **% con 1 decimal**, DSO y días como **número entero**.

### 5. Activar Azure Maps
- En Desktop el visual **Azure Maps** aparece en el panel de visualizaciones (ícono de mapa con la "A").
- Para que se vea al publicar, el administrador debe tener activado *Portal de administración › Configuración del inquilino › Opciones de objetos visuales › Azure Maps*. Si el mapa sale en blanco, casi siempre es por esa opción.
- Los visuales clásicos Map / Filled Map (Bing) están en retiro, así que no conviene usarlos en un reporte nuevo.

## Diseño sugerido (4 páginas)

Fondo claro con encabezado azul oscuro (#1F4E79). Pon en todas las páginas los mismos segmentadores, **sincronizados** (*Ver › Sincronizar segmentaciones*): **Año, Mes, Región, Estado, Segmento**.

### Página 1 – Resumen ejecutivo
- **Tarjetas KPI:** Ventas Netas · Crecimiento Ventas % · Margen % · Cobranza · % Efectividad Cobranza · Saldo por Cobrar · DSO (días)
- **Gráfico combinado** (columnas y líneas): Eje = `DimCalendario[AñoMes]`; columnas = Ventas Netas; línea = Cobranza
- **Azure Maps (burbujas por estado):** Latitud/Longitud = `DimEstado[Latitud]`/`[Longitud]`; Tamaño = Ventas Netas; Leyenda = `DimEstado[Region]`; Información sobre herramientas = Estado, Crecimiento Ventas %, % Efectividad Cobranza
- **Barras horizontales:** Ventas Netas por `DimEstado[Region]`

### Página 2 – Ventas geográficas
- **Azure Maps grande (burbujas por municipio):** Latitud/Longitud = `DimMunicipio[Latitud]`/`[Longitud]`; Tamaño = Ventas Netas; Leyenda = `DimEstado[Region]`; Información sobre herramientas = `DimMunicipio[Municipio]`, `DimEstado[Estado]`, Ventas Netas, Margen %, Clientes Activos.
  - Prueba también la **capa de mapa de calor** (*Formato › Capa de mapa de calor*) para ver dónde se concentran las ventas.
  - Prueba la **capa de columnas 3D** (Formato › Capa de barras), que se ve muy bien en presentaciones.
- **Top 10 municipios** (barras): Eje = `DimMunicipio[Municipio]`; Valor = Ventas Netas; Filtro del visual = *N superior* 10 por Ventas Netas
- **Matriz con jerarquía:** Filas = Región › Estado › Municipio; Valores = Ventas Netas, Ventas Año Anterior, Crecimiento Ventas %, Margen %, % Participación Ventas. Ponle iconos de formato condicional a Crecimiento %.
- **Anillo:** Ventas Netas por `DimProducto[Categoria]`

### Página 3 – Cobranzas y cartera
- **Tarjetas:** Cobranza · % Efectividad Cobranza · Cartera Vencida · % Cartera Vencida · Cartera > 90 días · Días Promedio de Cobro
- **Azure Maps "semáforo de cartera":** Latitud/Longitud = `DimMunicipio`; Tamaño = Cartera Vencida; Color de burbuja → *fx* › *Valor de campo* › medida **Color Cartera** (verde, naranja o rojo según el % vencido)
- **Barras apiladas de antigüedad:** Eje = `FactFacturas[RangoAntiguedad]`; Valor = Saldo por Cobrar (filtra para excluir "Pagada")
- **Columnas:** Cobranza por `DimCalendario[AñoMes]` con leyenda `FactCobranzas[FormaPago]`
- **Tabla de principales deudores:** Cliente, Estado, Municipio, Segmento, Saldo por Cobrar, Cartera > 90 días, Días Promedio de Cobro. Ordénala por saldo, de mayor a menor.

### Página 4 – Clientes y vendedores
- **Azure Maps de clientes (un punto por cliente):** Latitud/Longitud = `DimCliente[Latitud]`/`[Longitud]`; Tamaño = Ventas Netas; Leyenda = `DimCliente[Segmento]`
- **Tabla de vendedores:** Vendedor, Región, Ventas Netas, Meta Ventas, Cumplimiento Meta % (con barras de datos), Cobranza, Cartera Vencida
- **Dispersión:** X = Ventas Netas, Y = % Cartera Vencida, Detalle = Cliente. Sirve para ubicar a los clientes que compran mucho y pagan mal.

### Extra: página de tooltip
Crea una página pequeña (*Información de la página › Tamaño = Información sobre herramientas*) con un minigráfico de Ventas por mes y 3 KPIs. En cada mapa, activa *Información sobre herramientas › Página de informe*. Así, al pasar el mouse por un municipio verás su propio mini reporte.

## Shape Map (colorear el área de estados o municipios)
1. Descarga los límites de Venezuela en GeoJSON. Hay fuentes públicas como **geoBoundaries** (VEN ADM1/ADM2), **HDX/OCHA** (*Venezuela – Subnational Administrative Boundaries*) o **GADM**.
2. Conviértelos a **TopoJSON** en mapshaper.org (*Import › Export › TopoJSON*). Si el archivo pesa mucho, simplifícalo al 5–10 %.
3. Visual *Shape Map* → *Formato › Forma de mapa › Agregar mapa* → sube el TopoJSON. Ubicación = `DimEstado[Estado]` o `DimMunicipio[Municipio]`, y revisa en *Ver tipos de mapas* que los nombres coincidan.
   - Los nombres de los municipios se repiten en varios estados (hay muchos "Sucre", "Bolívar", "Miranda"…). Usa una clave que combine estado y municipio.

## Ideas para mejorar el reporte
- Usa tus datos reales manteniendo las mismas columnas: basta con reemplazar las hojas del Excel o apuntar a tu base de datos.
- Agrega un parámetro de **tasa BCV** para mostrar los montos en Bs.
- Si necesitas comparar contra una meta por estado, agrega metas por región o estado.
