# Plantillas-PBI-IA · Instrucciones para Claude

Biblioteca de plantillas Power BI (formato PBIP: modelo TMDL + reporte PBIR) que sirven de base para reportes nuevos.

## Antes de crear o modificar un reporte
1. Lee `catalogo.json` (o `README.md`) y elige la plantilla más parecida al pedido.
2. Lee su `PLANTILLA.md` y su `plantilla.json`: modelo, medidas con DAX, páginas, visuales con sus roles, estilo, grilla y `lecciones_pbir`.
3. Reutiliza todo lo que puedas: dimensiones (por ejemplo, la geografía de Venezuela de PBI-001), medidas, estilo y helpers de los generadores (`generadores/gen_report.py`).
4. Aplica las `lecciones_pbir` de la plantilla. Son errores reales que Power BI Desktop rechazó.

## Convenciones
- Cada plantilla vive en `plantillas/PBI-###_Tema/` con: `PLANTILLA.md`, `plantilla.json`, `pbip/`, `datos/`, `generadores/` y el logo.
- El ID `PBI-###` es correlativo. Una plantilla nueva se agrega a `README.md` y a `catalogo.json`.
- Tablas `Dim*` / `Fact*`. Medidas en la tabla `_Medidas`, organizadas en carpetas. Nombres en español.
- Lienzo 1280×720 con el estilo y la grilla de PBI-001, salvo que se pida otra cosa.
- Al cambiar una plantilla: regenera con los generadores (no edites a mano lo que el script produce), actualiza el historial de versiones en `PLANTILLA.md` y la versión en `plantilla.json`.
- Mapas: solo `azureMap` (Bing `map`/`filledMap` está en retiro).
- No subas cachés de Power BI (`.pbi/cache.abf`, `localSettings.json`); el `.gitignore` ya las excluye.
