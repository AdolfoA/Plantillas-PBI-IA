# Biblioteca de plantillas Power BI

Catálogo de modelos y reportes base reutilizables. Cada plantilla tiene su propia carpeta con:
- `PLANTILLA.md`: ficha para leer.
- `plantilla.json`: manifiesto técnico (tablas, medidas, visuales, estilo y lecciones aprendidas).
- El proyecto PBIP, los datos de ejemplo y los scripts generadores.

**Repositorio:** https://github.com/AdolfoA/Plantillas-PBI-IA

**Para Claude:** antes de crear un reporte nuevo, revisa este catálogo y la ficha de la plantilla que más se parezca. Reutiliza su modelo, sus medidas, su estilo y su grilla, y aplica sus lecciones aprendidas.

## Plantillas

| ID | Nombre | Dominio | Geografía | Páginas | Estado | Carpeta |
|---|---|---|---|---|---|---|
| PBI-001 | Ventas y Cobranzas con Geolocalización – Venezuela | Comercial / CxC | Venezuela: estados y municipios (lat/lon) | 4 | ✅ Probada | [`plantillas/PBI-001_Geolocalizacion/`](plantillas/PBI-001_Geolocalizacion/PLANTILLA.md) |

## Componentes reutilizables

| Componente | Origen | Uso |
|---|---|---|
| Geografía de Venezuela (24 estados, 335 municipios con coordenadas) | PBI-001 · `datos/*.csv`, `generadores/geo_ve.py` | Cualquier mapa de Venezuela |
| Estilo "Tema Ventas VE" (encabezado, paleta, grilla 1280×720) | PBI-001 · `plantilla.json › estilo` | Apariencia estándar de los reportes |
| Medidas de cartera (Saldo, Vencida, > 90 días, DSO, antigüedad) | PBI-001 · `plantilla.json › modelo.medidas` | Reportes de CxC |
| Tabla de calendario en español | PBI-001 · `DimCalendario` | Todos los modelos |

## Convenciones
- **ID:** `PBI-###` correlativo. **Carpeta:** `plantillas/PBI-###_Tema` (por ejemplo `PBI-001_Geolocalizacion`).
- **Formato:** PBIP (TMDL + PBIR) para poder versionar y generar por código.
- **Nombres:** tablas `Dim*` / `Fact*`; medidas en la tabla `_Medidas`, organizadas en carpetas.
- **Lienzo:** 1280×720 con el encabezado y la grilla de PBI-001, salvo que la plantilla diga otra cosa.
- Al agregar una plantilla nueva, súmala a la tabla de arriba y a `catalogo.json`.
