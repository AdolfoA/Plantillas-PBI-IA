# Generadores de PBI-001

Scripts que regeneran la plantilla completa por código (Python 3 + pandas, numpy, openpyxl, Pillow; matplotlib es opcional).

| Orden | Script | Qué genera |
|---|---|---|
| 1 | `gen.py` | Datos de ejemplo → `../datos/` (Excel + CSV de coordenadas). Semilla fija = mismos datos cada vez |
| 2 | `gen_pbip.py` | Modelo semántico TMDL → `../pbip/Ventas_Cobranzas_VE/*.SemanticModel` y `model_index.json` |
| 3 | `gen_report.py` | Reporte PBIR (páginas, visuales, tema y logo) → `../pbip/Ventas_Cobranzas_VE/*.Report` |

`geo_ve.py` contiene la geografía de Venezuela (estados y municipios con coordenadas) y la usa `gen.py`.

```bash
cd generadores
python gen.py && python gen_pbip.py && python gen_report.py
```

Antes de abrir el .pbip, ajusta `RUTA_WIN` en `gen_pbip.py` a la ruta del Excel en tu equipo. También puedes cambiarla después en Power BI, en el parámetro **RutaExcel**.

**Para crear una plantilla nueva a partir de esta:** copia la carpeta de la plantilla y modifica `MEASURES` y `RELS` en `gen_pbip.py`, y las secciones de páginas (`Page(...)`) en `gen_report.py`. Las funciones `azmap`, `kpi_cards`, `bar`, `combo`, `donut`, `table`, `matrix`, `scatter` y `slicer` ya traen los roles PBIR correctos.
